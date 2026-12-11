# SPDX-FileCopyrightText: All Contributors to the PyTango project
# SPDX-License-Identifier: LGPL-3.0-or-later

"""The :class:`attribute` descriptor of the high-level API."""

import inspect

from tango import AttrWriteType
from tango.attr_data import AttrData
from tango.utils import get_attribute_type_format, set_complex_value


class attribute(AttrData):
    '''
    Declares a new tango attribute in a :class:`Device`. To be used
    like the python native :obj:`property` function. For example, to
    declare a scalar, `tango.DevDouble`, read-only attribute called
    *voltage* in a *PowerSupply* :class:`Device` do::

        class PowerSupply(Device):

            voltage = attribute()

            def read_voltage(self):
                return 999.999

    The same can be achieved with::

        class PowerSupply(Device):

            @attribute
            def voltage(self):
                return 999.999


    .. note::
        avoid using *dformat* parameter. If you need a SPECTRUM
        attribute of say, boolean type, use instead ``dtype=(bool,)``.

    Example of an integer writable attribute with a customized label,
    unit and description::

        class PowerSupply(Device):

            current = attribute(label="Current", unit="mA", dtype=int,
                                access=AttrWriteType.READ_WRITE,
                                doc="the power supply current")

            def init_device(self):
                Device.init_device(self)
                self._current = -1

            def read_current(self):
                return self._current

            def write_current(self, current):
                self._current = current

    The same, but using attribute as a decorator::

        class PowerSupply(Device):

            def init_device(self):
                Device.init_device(self)
                self._current = -1

            @attribute(label="Current", unit="mA", dtype=int)
            def current(self):
                """the power supply current"""
                return 999.999

            @current.write
            def current(self, current):
                self._current = current

    In this second format, defining the `write` implicitly sets the attribute
    access to READ_WRITE.

    From within device code, the read, write and is_allowed handlers of a
    statically defined attribute can be called directly via the attribute,
    using ``self.<attr>.read()``, ``self.<attr>.write(value)`` and
    ``self.<attr>.is_allowed(request_type)``. These run the user handlers with
    the user's own decorators applied (e.g. :class:`~tango.DebugIt`), so for::

        class PowerSupply(Device):

            @attribute(dtype=int, access=AttrWriteType.READ_WRITE)
            @DebugIt()
            def current(self):
                return self._current

            @current.write
            @DebugIt()
            def current(self, value):
                self._current = value

            @command
            def step_up(self):
                if self.current.is_allowed(AttReqType.WRITE_REQ):
                    self.current.write(self.current.read() + 1)

    ``self.current.read()`` runs the ``DebugIt``-decorated read handler.
    Similarly, ``self.current.write(...)`` runs the decorated write handler.
    The same would apply for the `is_allowed` method, if it was defined.
    In this example, there isn't one, but PyTango provides a default implementation
    that always returns ``True``.
    These accessors are a shortcut allowing a direct call to your methods, so Tango's
    internal mechanisms that run when remote clients access your attributes:
    i.e., `always_executed_hook`, `read_attr_hardware`, is_allowed handlers,
    and telemetry, are not triggered.
    The direct calls will also skip the side effect of setting the attribute value
    that PyTango does for you with high-level API.
    The direct methods are available on any :class:`~tango.Attribute` object of
    a high-level attribute, whether it comes from the attribute itself or from a
    :class:`~tango.MultiAttribute` lookup.
    The ``write`` method is provided only by writable
    :class:`~tango.WAttribute` objects.
    This facility supports static and dynamically added high-level
    :class:`tango.server.attribute` objects. Classic API attributes, and dynamic
    attributes added as low-level :class:`~tango.Attr`/:class:`~tango.AttrData`
    objects, raise :class:`NotImplementedError` when these methods are called.

    Your handler is called exactly as you wrote it, so the call returns an
    awaitable only if your handler is a coroutine function. In
    :obj:`~tango.GreenMode.Asyncio` green mode that is normally the case::

        @command
        async def step_up(self):
            value = await self.current.read()
            await self.current.write(value + 1)

    When the attribute has no is_allowed handler, ``is_allowed`` answers
    ``True`` in the green mode of your device, so it can be awaited like the
    rest.

    .. warning::
        Do not keep a reference to a runtime attribute object across a
        :meth:`~tango.server.Device.remove_attribute` call. Removing an attribute
        destroys the C++ object the wrapper points at, and any later use of it,
        these direct calls included, works on freed memory. Look the attribute up
        again after the removal instead.

    Receives multiple keyword arguments:

    :param name:
        attribute name. `Default:` name of decorated read method, or variable assigned to.
    :type name: str

    :param dtype:
        Data type (see :ref:`Data type equivalence <pytango-hlapi-datatypes>`).
        `Default:` :obj:`~tango.CmdArgType.DevDouble` (:obj:`float`).
    :type dtype: :obj:`~tango.CmdArgType`

    :param dformat:
        Data format: :obj:`~tango.AttrDataFormat.SCALAR` (0D),
        :obj:`~tango.AttrDataFormat.SPECTRUM` (1D) or
        :obj:`~tango.AttrDataFormat.IMAGE` (2D).
        `Default:` :obj:`~tango.AttrDataFormat.SCALAR`.
    :type dformat: :obj:`~tango.AttrDataFormat`

    :param max_dim_x:
        Maximum size for x dimension (ignored for :obj:`~tango.AttrDataFormat.SCALAR`
        format).
        `Default:` ``1``.
    :type max_dim_x: int

    :param max_dim_y:
        Maximum size for y dimension (ignored for :obj:`~tango.AttrDataFormat.SCALAR`
        and :obj:`~tango.AttrDataFormat.SPECTRUM` formats).
        `Default:` ``0``.
    :type max_dim_y: int

    :param enum_labels:
        List of enumeration label strings (for enum data type).
        `Default:` :obj:`None`.
    :type enum_labels: list | tuple | None

    :param access:
        Type of the attribute: read-only / read-write / write-only/ read-with-write.
        `Default:` :obj:`~tango.AttrWriteType.READ`.
    :type access: :obj:`~tango.AttrWriteType`

    :param fget:
        Read method name or method object. If not provided, then PyTango will
        search the method, named ``"read_<attr_name>"``.
    :type fget: :obj:`str` | :obj:`callable`

    :param fread:
        Alias for parameter ``fget``
    :type fread: :obj:`str` | :obj:`callable`

    :param fset:
        Write method name or method object. If not provided, then PyTango will
        search the method, named ``"write_<attr_name>"``.
    :type fset: :obj:`str` | :obj:`callable`

    :param fwrite:
        Alias for parameter ``fset``
    :type fwrite: :obj:`str` | :obj:`callable`

    :param fisallowed:
        Is-allowed method name or method object. If not provided, then PyTango
        will search the method, named ``"is_<attr_name>_allowed"``.
    :type fisallowed: :obj:`str` | :obj:`callable`

    :param doc:
        Attribute description.
        `Default:` ``""`` [Note_1]_
    :type doc: str

    :param description:
        Alias for parameter ``doc``.
    :type doc: str

    :param label:
        Attribute label for user interfaces.
        `Default:` ``"<attr_name>"``.
    :type label: str

    :param display_level:
        Display level on user interfaces.
        `Default:` :obj:`~tango.DispLevel.OPERATOR`.
    :type display_level: :obj:`~tango.DispLevel`

    :param unit:
        Physical units the attribute value is in.
        `Default:` ``""``.
    :type unit: str

    :param standard_unit:
        The conversion factor to transform attribute's value into SI units.
        `Default:` ``""`` [Note_2]_
    :type standard_unit: str | int | float | None

    :param display_unit:
        The conversion factor to transform attribute's value into value usable
        in user interfaces (hint for clients).
        `Default:` ``""`` [Note_2]_
    :type display_unit: str | int | float | None

    :param format:
        Attribute representation format for user interfaces.
        `Default:` ``"6.2f"``.
    :type format: str

    :param min_value:
        Minimum allowed value.
        `Default:` :obj:`None` [Note_2]_
    :type min_value: str | int | float | None

    :param max_value:
        Maximum allowed value.
        `Default:` :obj:`None` [Note_2]_
    :type max_value: str | int | float | None

    :param min_alarm:
        Minimum value to trigger attribute quality to be :obj:`tango.AttrQuality.ALARM`.
        `Default:` :obj:`None` [Note_2]_
    :type min_alarm: str | int | float | None

    :param max_alarm:
        Maximum value to trigger attribute quality to be :obj:`tango.AttrQuality.ALARM`.
        `Default:` :obj:`None` [Note_2]_
    :type max_alarm: str | int | float | None

    :param min_warning:
        Minimum value to trigger attribute quality to be
        :obj:`tango.AttrQuality.WARNING`.
        `Default:` :obj:`None` [Note_2]_
    :type min_warning: str | int | float | None

    :param max_warning:
        Maximum value to trigger attribute quality to be
        :obj:`tango.AttrQuality.WARNING`.
        `Default:` :obj:`None` [Note_2]_
    :type max_warning: str | int | float | None

    :param abs_change:
        Minimum absolute change of attribute value, that causes the change event.
        E.g., ``abs_change = 1`` will generate an event when:
        (current - previous) > 1.
        `Default:` :obj:`None` [Note_2]_
    :type abs_change: str | int | float | None

    :param rel_change:
        Minimum relative change (%) of attribute value, that causes change event.
        E.g., ``rel_change = 1`` will generate an event when:
        (current - previous) / previous > 1%.
        `Default:` :obj:`None` [Note_2]_
    :type rel_change: str | int | float | None

    :param alarm_event_implemented:
        indicates if alarm event for this attribute emitted by the code `Default:` False
    :type alarm_event_implemented: bool

    :param alarm_event_detect:
        enable or disable filtering for alarm event emitted by the code. `Default:` False
    :type alarm_event_detect: bool

    :param change_event_implemented:
        indicates if change event for this attribute emitted by the code `Default:` False
    :type change_event_implemented: bool

    :param change_event_detect:
        enable or disable filtering for change event emitted by the code. E.g., if user emits event,
        by the value changed less, then abs_change or rel_change - event will be filtered out  `Default:` False
    :type change_event_detect: bool

    :param period:
        Time of periodic event generation in milliseconds. This is the
        minimum time between periodic events.
        `Default:` :obj:`None` [Note_2]_
    :type period: str | int | None

    :param archive_abs_change:
        Minimum absolute change of attribute value, that causes the archive event.
        E.g., ``archive_abs_change = 1`` will generate an event when:
        (current - previous) > 1.
        `Default:` :obj:`None` [Note_2]_
    :type archive_abs_change: str | int | float | None

    :param archive_rel_change:
        Minimum relative change (%) of attribute value, that causes archive event.
        E.g., ``archive_rel_change = 1`` will generate an event when:
        (current - previous) / previous > 1%.
        `Default:` :obj:`None` [Note_2]_
    :type archive_rel_change: str | int | float | None

    :param archive_period:
        Time, after which the conditions of archive event are checked in milliseconds.
        `Default:` :obj:`None` [Note_2]_
    :type archive_period: str | int | None

    :param archive_event_implemented:
        indicates if archive event for this attribute emitted by the code `Default:` False
    :type archive_event_implemented: bool

    :param archive_event_detect:
        enable or disable filtering for archive event emitted by the code. E.g., if user emits event,
        by the value changed less, then archive_abs_change or archive_rel_change - event will be filtered out
        `Default:` False
    :type archive_event_detect: bool

    :param delta_val:
        RDS (Read Different Set) difference between written and read values
        that triggers the :obj:`tango.AttrQuality.ALARM` quality.
        `Default:` :obj:`None` [Note_2]_
    :type delta_val: str

    :param delta_t:
        Minimum time, after which RDS (Read Different Set) difference
        is checked in milliseconds.
        `Default:` :obj:`None` [Note_2]_
    :type delta_t: str | int | None

    :param polling_period:
        Device polling period in milliseconds.
        `Default:` ``-1`` (no polling) [Note_3]_
    :type polling_period: int

    :param memorized:
        Attribute must be memorized. If :obj:`True`, the latest written value is
        stored in the Tango database (see also ``hw_memorized``).
        `Default:` :obj:`False`.
    :type memorized: bool

    :param hw_memorized:
        If :obj:`True`, memorized value will be restored by calling the attribute
        write method at startup and after each Init command
        (only applies if ``memorized`` is :obj:`True`).
        `Default:` :obj:`False`.
    :type hw_memorized: bool

    :param data_ready_event_implemented:
        indicates if data ready event for this attribute emitted by the code `Default:` False
    :type data_ready_event_implemented: bool

    :param class_name:
        name of the device class to which the attribute belongs
        (only used for error reporting when creating the attribute).
        `Default:` :obj:`None`
    :type class_name: str

    :param green_mode:
        Default green mode for read/write/isallowed functions.
        If True, run with green mode executor, otherwise run directly.
        `Default:` :obj:`True`.
    :type green_mode: bool

    :param read_green_mode:
        Green mode for read function.
        `Default:` value of ``green_mode``.
    :type read_green_mode: bool

    :param write_green_mode:
        Green mode for write function.
        `Default:` value of ``green_mode``.
    :type write_green_mode: bool

    :param isallowed_green_mode:
        Green mode for is_allowed function.
        `Default:` value of ``green_mode``.
    :type isallowed_green_mode: bool

    :param forwarded:
        If :obj:`True`, the attribute should be forwarded.
        `Default:` :obj:`False`.
    :type forwarded: bool

    .. [Note_1]

    .. note::
        If the attribute is defined with the `@attribute` decorator,
        then the read method docstring can be used to as the attribute description.
        The `doc` kwarg has the highest priority, then `description` kwarg,
        and then docstring::

            class TestDevice(Device):

                @attribute
                def my_attr1(self) -> float:
                    """This will be used as the docstring for my_attr1"""
                    return 1.5

                my_attr2 = attribute()

                def read_my_attr2(self) -> float:
                    """This docstring WON'T be used as the description"""
                    return 2.5

                @attribute(doc="This will be used as the docstring for my_attr3)
                def my_attr3(self) -> float:
                    """This docstring WON'T be used as the description"""
                    return 1.5

    .. [Note_2]

    .. note::
        The parameters , ``min_value``, ``max_value``, ``min_alarm``, ``max_alarm``,
        ``min_warning``, ``max_warning``, ``delta_val``,
        ``abs_change``, ``archive_abs_change``,
        must be a valid numerical value, represented as either a string, int or float
        compatible with the attribute's data type.

        Parameters ``standard_unit``, ``display_unit``,
        ``rel_change`` and ``archive_rel_change`` must be a valid numerical
        value, represented as either a string, int or float.

        Parameters ``period``, ``archive_period`` and ``delta_t``, must be
        a valid integer value, represented as either a string or int.

        In all cases, the value can also be :obj:`None`, or an empty string,
        to use the default. Typically, disabled.

    .. [Note_3]

    .. warning::
        The ``polling_period`` from the code is used *ONLY* if there is no polling period value stored in the Tango DB.
        After the first run, the value from the code will be stored in the Tango DB
        and will used for the following runs, even if the value in code is changed later.
        And vice versa: if the value in the Tango DB was changed (e.g. in Jive), but the code was not,
        the new value from the DB will be used.
        The value from the code will only be used again if the value in DB was deleted. Think of it like a default.

    .. versionadded:: 8.1.7
        added green_mode, read_green_mode and write_green_mode options

    .. versionadded:: 10.1.0
        added alarm_event_implemented, alarm_event_detect,
        change_event_implemented, change_event_detect,
        archive_event_implemented, archive_event_detect,
        data_ready_event_implemented options

    .. versionadded:: 10.3.2
        read, write and is_allowed handlers can be called from device code via
        ``self.<attr>.read()``, ``self.<attr>.write(value)`` and
        ``self.<attr>.is_allowed(request_type)``
    '''

    def __init__(self, fget=None, **kwargs):
        # User read/write/is_allowed methods will be captured during method patching
        self._read_user_method = None
        self._write_user_method = None
        self._isallowed_user_method = None

        self._kwargs = dict(kwargs)
        self.name = kwargs.pop("name", None)
        class_name = kwargs.pop("class_name", None)
        forward = kwargs.get("forwarded", False)
        if forward:
            kwarg_copy = dict(kwargs)
            for k in ["name", "label", "forwarded"]:
                kwarg_copy.pop(k, None)
            if len(kwarg_copy):
                raise TypeError("Forwarded attributes only support 'label' and 'name' arguments")
        else:
            green_mode = kwargs.pop("green_mode", True)
            self.read_green_mode = kwargs.pop("read_green_mode", green_mode)
            self.write_green_mode = kwargs.pop("write_green_mode", green_mode)
            self.isallowed_green_mode = kwargs.pop("isallowed_green_mode", green_mode)

            if not fget:
                fget = kwargs.pop("fread", None)

            if fget:
                if inspect.isroutine(fget):
                    self.fget = fget
                    if "doc" not in kwargs and "description" not in kwargs and fget.__doc__ is not None:
                        kwargs["doc"] = fget.__doc__
                kwargs["fget"] = fget

            fset = kwargs.pop("fwrite", kwargs.pop("fset", None))
            if fset:
                if inspect.isroutine(fset):
                    self.fset = fset
                kwargs["fset"] = fset

            fisallowed = kwargs.pop("fisallowed", None)
            if fisallowed:
                if inspect.isroutine(fisallowed):
                    self.fisallowed = fisallowed
                kwargs["fisallowed"] = fisallowed

        super().__init__(self.name, class_name)
        self.__doc__ = kwargs.get("doc", kwargs.get("description", "TANGO attribute"))
        if "dtype" in kwargs:
            dtype = kwargs["dtype"]
            dformat = kwargs.get("dformat")
            dtype, dformat, enum_labels = get_attribute_type_format(dtype, dformat, kwargs.get("enum_labels"))
            kwargs["dtype"], kwargs["dformat"] = dtype, dformat
            if enum_labels:
                kwargs["enum_labels"] = enum_labels
        self.build_from_dict(kwargs)

    def get_attribute(self, obj):
        return obj.get_device_attr().get_attr_by_name(self.attr_name)

    # --------------------
    # descriptor interface
    # --------------------

    def __get__(self, obj, objtype):
        if obj is None:
            return self
        return self.get_attribute(obj)

    def __set__(self, obj, value):
        attr = self.get_attribute(obj)
        set_complex_value(attr, value)

    def __delete__(self, obj):
        obj.remove_attribute(self.attr_name)

    def setter(self, fset):
        """
        To be used as a decorator, ``@attribute.setter``. Defines the decorated method
        as the write attribute method to be called when a client writes
        the attribute. Equivalent to ``@attribute.write``.
        """
        self.fset = fset
        if self.attr_write == AttrWriteType.READ:
            if getattr(self, "fget", None):
                self.attr_write = AttrWriteType.READ_WRITE
            else:
                self.attr_write = AttrWriteType.WRITE
        return self

    def write(self, fset):
        """
        To be used as a decorator, ``@attribute.write``. Defines the decorated method
        as the write attribute method to be called when a client writes
        the attribute. Equivalent to ``@attribute.setter``.
        """
        return self.setter(fset)

    def getter(self, fget):
        """
        To be used as a decorator, ``@attribute.getter``. Defines the decorated method
        as the read attribute method to be called when a client reads
        the attribute. Equivalent to ``@attribute.read``.
        """
        self.fget = fget
        if self.attr_write == AttrWriteType.WRITE:
            if getattr(self, "fset", None):
                self.attr_write = AttrWriteType.READ_WRITE
            else:
                self.attr_write = AttrWriteType.READ
        return self

    def read(self, fget):
        """
        To be used as a decorator, ``@attribute.read``. Defines the decorated method
        as the read attribute method to be called when a client reads
        the attribute. Equivalent to ``@attribute.getter``.
        """
        return self.getter(fget)

    def is_allowed(self, fisallowed):
        """
        To be used as a decorator, ``@attribute.is_allowed``. Defines the decorated
        method as the is allowed attribute method
        """
        self.fisallowed = fisallowed
        return self

    def __call__(self, fget):
        return type(self)(fget=fget, **self._kwargs)
