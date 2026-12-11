# SPDX-FileCopyrightText: All Contributors to the PyTango project
# SPDX-License-Identifier: LGPL-3.0-or-later
import asyncio
import time

import pytest

from tango import AttrWriteType, GreenMode, get_device_proxy
from tango.server import Device, attribute
from tango.test_utils import DeviceTestContext

A_BIT = 0.5
SLOW_READ_TIME = 0.5
SHORT_TIMEOUT = 0.05
LONG_TIMEOUT = 3.0


class ValueDevice(Device):
    _value = 0

    @attribute(dtype=int, access=AttrWriteType.READ_WRITE)
    def value(self):
        return self._value

    @value.write
    def set_value(self, value):
        self._value = value

    @attribute(dtype=int)
    def slow(self):
        time.sleep(SLOW_READ_TIME)
        return 1


@pytest.fixture
def device_access():
    context = DeviceTestContext(ValueDevice)
    with context:
        yield context.get_device_access()


@pytest.mark.asyncio
async def test_wait_inside_running_event_loop_raises_without_sending_the_request(device_access):
    proxy = await get_device_proxy(device_access, green_mode=GreenMode.Asyncio)

    with pytest.raises(RuntimeError, match="await the call"):
        proxy.write_attribute("value", 1, wait=True)

    await asyncio.sleep(A_BIT)
    assert (await proxy.read_attribute("value")).value == 0


def test_wait_outside_event_loop_returns_the_result(device_access):
    proxy = get_device_proxy(device_access, green_mode=GreenMode.Asyncio, wait=True)

    proxy.write_attribute("value", 1, wait=True)

    assert proxy.read_attribute("value", wait=True).value == 1


@pytest.mark.asyncio
async def test_timeout_without_wait_raises_timeout_error(device_access):
    proxy = await get_device_proxy(device_access, green_mode=GreenMode.Asyncio)

    with pytest.raises(TimeoutError):
        await proxy.read_attribute("slow", timeout=SHORT_TIMEOUT)


@pytest.mark.asyncio
async def test_timeout_without_wait_counts_from_the_call_while_the_event_loop_is_blocked(device_access):
    proxy = await get_device_proxy(device_access, green_mode=GreenMode.Asyncio)

    pending_reading = proxy.read_attribute("slow", timeout=SHORT_TIMEOUT)
    # Blocks the event loop until both the timeout and the read are over
    time.sleep(SLOW_READ_TIME + A_BIT)

    with pytest.raises(TimeoutError):
        await pending_reading


@pytest.mark.asyncio
async def test_timeout_without_wait_returns_the_result_in_time(device_access):
    proxy = await get_device_proxy(device_access, green_mode=GreenMode.Asyncio, timeout=LONG_TIMEOUT)

    assert (await proxy.read_attribute("value", timeout=LONG_TIMEOUT)).value == 0


def test_timeout_with_wait_outside_event_loop_raises_timeout_error(device_access):
    proxy = get_device_proxy(device_access, green_mode=GreenMode.Asyncio, wait=True)

    with pytest.raises(TimeoutError):
        proxy.read_attribute("slow", wait=True, timeout=SHORT_TIMEOUT)
