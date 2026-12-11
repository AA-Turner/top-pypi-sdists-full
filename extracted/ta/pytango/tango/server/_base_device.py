# SPDX-FileCopyrightText: All Contributors to the PyTango project
# SPDX-License-Identifier: LGPL-3.0-or-later

"""The :class:`BaseDevice` implementation shared by every high-level device."""

import sys
from typing import ClassVar

from tango import DevState
from tango._internal.attribute_access import associate_device_attributes
from tango._internal.telemetry import (
    _call_tracer_provider_factory,
    _DummyTracer,
    _telemetry_runtime,
)
from tango.constants import TELEMETRY_SUPPORTED, StatusNotSet
from tango.device_server import LatestDeviceImpl, _populate_device_properties
from tango.telemetry import get_telemetry_tracer_provider_factory

from ._run import run


class BaseDevice(LatestDeviceImpl):
    """
    Base device class for the High level API.

    It should not be used directly, since this class is not an
    instance of MetaDevice. Use tango.server.Device instead.
    """

    DEVICE_CLASS_DESCRIPTION: ClassVar[str | None] = None
    """Description of the device class (optional).

    If not specified, the class docstring is used.
    Available to clients via :meth:`tango.DeviceProxy.description`.
    Use as a class variable.

    :meta hide-value:
    """

    DEVICE_CLASS_INITIAL_STATUS: ClassVar[str] = StatusNotSet
    """Initial status string for all instances of the device (optional).

    Use as a class variable.

    :meta hide-value:
    """

    DEVICE_CLASS_INITIAL_STATE: ClassVar[DevState] = DevState.UNKNOWN
    """Initial state value for all instances of the device (optional).

    Use as a class variable.

    :meta hide-value:
    """

    def __init__(self, cl, name):
        self._tango_properties = {}
        self._tango_telemetry_config = None
        self._tango_telemetry_tracer_provider = None
        self._tango_telemetry_tracer = None
        if self.DEVICE_CLASS_DESCRIPTION is not None:
            dev_desc = self.DEVICE_CLASS_DESCRIPTION
        elif self.__doc__:
            dev_desc = self.__doc__
        else:
            dev_desc = "A TANGO device"
        dev_state = self.DEVICE_CLASS_INITIAL_STATE
        dev_status = self.DEVICE_CLASS_INITIAL_STATUS
        LatestDeviceImpl.__init__(self, cl, name, dev_desc, dev_state, dev_status)
        associate_device_attributes(self)
        self.__refresh_telemetry_tracer(force=True)
        self.init_device()

    def init_device(self):
        """
        Code to handle device initialisation.

        This method is called automatically when the device starts,
        but before it is available to clients (i.e., before it is "exported").
        It also gets called if the device is re-initialised by a call to the
        ``Init`` command (after :meth:`~tango.server.Device.delete_device`).

        Default implementation calls :meth:`get_device_properties`

        If overwriting this method, it is important to call the super class
        method first:

        - For synchronous devices: ``super().init_device()``
        - For asyncio green mode devices: ``await super().init_device()``
        """
        self.get_device_properties()

    def delete_device(self):
        """
        Code to handle device clean-up.

        This method is called automatically when the device is shut down gracefully.
        It also gets called if the device is re-initialised by a call to the ``Init``
        command (before a new call to :meth:`~tango.server.Device.init_device`).

        If overwriting this method, it is important to call the super class
        method last:

        - For synchronous devices: ``super().delete_device()``
        - For asyncio green mode devices: ``await super().delete_device()``
        """

    def read_attr_hardware(self, attr_list):
        return LatestDeviceImpl.read_attr_hardware(self, attr_list)

    def dev_state(self):
        return LatestDeviceImpl.dev_state(self)

    def dev_status(self):
        return LatestDeviceImpl.dev_status(self)

    def get_device_properties(self, ds_class=None):
        _populate_device_properties(self, ds_class, is_high_level_api=True)

    def always_executed_hook(self):
        """
        Tango always_executed_hook. Default implementation does
        nothing
        """

    def server_init_hook(self):
        """
        Tango server_init_hook.  Called once the device server admin device
        (DServer) is exported.
        Default implementation does nothing.
        """

    def initialize_dynamic_attributes(self):
        """
        Method executed at initializion phase to create dynamic
        attributes. Default implementation does nothing. Overwrite
        when necessary.

        .. note::
            This method is only called once when the device server starts,
            after init_device(), but before the device is marked as exported.
            If the Init command is executed on the device, the
            initialize_dynamic_attributes() method will not be called again.
        """

    @classmethod
    def run_server(cls, args=None, **kwargs):
        """Run the class as a device server.
        It is based on the tango.server.run method.

        The difference is that the device class
        and server name are automatically given.

        Args:
            args (iterable): args as given in the tango.server.run method
                             without the server name. If None, the sys.argv
                             list is used
            kwargs: the other keywords argument are as given
                    in the tango.server.run method.
        """
        if args is None:
            args = sys.argv[1:]
        args = [cls.__name__, *args]
        green_mode = getattr(cls, "green_mode", None)
        kwargs.setdefault("green_mode", green_mode)
        return run((cls,), args, **kwargs)

    def __get_telemetry_config(self) -> tuple[bool, bool, tuple]:
        enabled = self._is_telemetry_enabled()
        tracing_enabled = enabled and self._is_telemetry_tracing_enabled()
        endpoints = ()
        if tracing_enabled:
            endpoints = tuple(self._get_telemetry_tracing_endpoints())
        return enabled, tracing_enabled, endpoints

    def __refresh_telemetry_tracer(self, force=False):
        config = self.__get_telemetry_config()
        if not force and self._tango_telemetry_config == config:
            return self._tango_telemetry_tracer

        tracing_enabled = config[1]
        if tracing_enabled:
            class_name = self.get_device_class().get_name()
            device_name = self.get_name()
            tracer_provider = self.create_telemetry_tracer_provider(class_name, device_name)
            tracer = self.create_telemetry_tracer(tracer_provider)
        else:
            tracer_provider = None
            tracer = _DummyTracer()

        self.__replace_telemetry_tracer(tracer_provider, tracer, config)
        return tracer

    def __replace_telemetry_tracer(self, tracer_provider, tracer, config):
        self.__shutdown_telemetry_tracer_provider()
        self._tango_telemetry_config = config
        self._tango_telemetry_tracer_provider = tracer_provider
        self._tango_telemetry_tracer = tracer

    def __shutdown_telemetry_tracer_provider(self):
        tracer_provider = self._tango_telemetry_tracer_provider
        if tracer_provider is None:
            return
        force_flush = getattr(tracer_provider, "force_flush", None)
        if callable(force_flush):
            force_flush(timeout_millis=500)
        shutdown = getattr(tracer_provider, "shutdown", None)
        if callable(shutdown):
            shutdown()

    def create_telemetry_tracer_provider(self, class_name, device_name) -> "opentelemetry.trace.TracerProvider":  # noqa: F821
        """Factory method returning a TracerProvider for telemetry.

        The default implementation can be overridden.

        .. versionadded:: 10.0.0
        """
        endpoints = tuple(self._get_telemetry_tracing_endpoints())
        _telemetry_runtime.warn_if_telemetry_requested(endpoints=endpoints)
        tracer_provider_factory = get_telemetry_tracer_provider_factory()
        return _call_tracer_provider_factory(
            tracer_provider_factory,
            class_name,
            device_name,
            endpoints=endpoints,
        )

    def create_telemetry_tracer(self, device_tracer_provider) -> "opentelemetry.trace.Tracer":  # noqa: F821
        """Factory method returning a Tracer for telemetry.

        The default implementation can be overridden.

        .. versionadded:: 10.0.0
        """
        return _telemetry_runtime.create_device_telemetry_tracer(device_tracer_provider)

    def get_telemetry_tracer(self) -> "opentelemetry.trace.Tracer":  # noqa: F821
        """Returns device telemetry tracer, or None if telemetry not supported.

        .. versionadded:: 10.0.0
        """
        if not TELEMETRY_SUPPORTED:
            return None
        self.__refresh_telemetry_tracer()
        return self._tango_telemetry_tracer
