# SPDX-FileCopyrightText: All Contributors to the PyTango project
# SPDX-License-Identifier: LGPL-3.0-or-later
import asyncio
import gc
import time
import warnings
import weakref
from concurrent.futures import ThreadPoolExecutor

import pytest

from tango import DeviceProxy, EventType, GreenMode, PyTangoUserWarning, get_device_proxy
from tango.green import get_executor
from tango.server import Device, attribute, command
from tango.test_utils import DeviceTestContext

EVENT_TIMEOUT = 3.0


class ValueDevice(Device):
    _value = 0.0

    def init_device(self):
        super().init_device()
        self.set_change_event("value", True, False)

    @attribute(dtype=float)
    def value(self):
        return self._value

    @command(dtype_in=float)
    def push_value(self, value):
        self._value = value
        self.push_change_event("value", value)


@pytest.fixture
def device_access():
    context = DeviceTestContext(ValueDevice)
    with context:
        yield context.get_device_access()


async def read_value(device_access):
    proxy = await get_device_proxy(device_access, green_mode=GreenMode.Asyncio)
    reading = await proxy.read_attribute("value")
    return reading.value


def test_proxy_works_in_consecutive_event_loops(device_access):
    assert asyncio.run(read_value(device_access)) == 0.0
    assert asyncio.run(read_value(device_access)) == 0.0


def test_proxy_works_in_event_loop_started_after_executor(device_access):
    get_executor(GreenMode.Asyncio)
    assert asyncio.run(read_value(device_access)) == 0.0


def test_proxy_works_in_event_loop_of_another_thread(device_access):
    async def read_here_and_in_another_thread():
        here = await read_value(device_access)
        there = await asyncio.to_thread(asyncio.run, read_value(device_access))
        return here, there

    assert asyncio.run(read_here_and_in_another_thread()) == (0.0, 0.0)


def test_waiting_proxy_works_after_event_loop_is_closed(device_access):
    asyncio.run(read_value(device_access))
    proxy = get_device_proxy(device_access, green_mode=GreenMode.Asyncio, wait=True)
    assert proxy.read_attribute("value", wait=True).value == 0.0


def test_nonblocking_proxy_works_after_event_loop_in_another_thread_closes(device_access):
    with ThreadPoolExecutor(max_workers=1) as pool:
        assert pool.submit(asyncio.run, read_value(device_access)).result() == 0.0

    pending_proxy = get_device_proxy(device_access, green_mode=GreenMode.Asyncio, wait=False)
    assert asyncio.isfuture(pending_proxy)
    loop = pending_proxy.get_loop()
    try:
        proxy = loop.run_until_complete(pending_proxy)
        assert proxy.read_attribute("value", wait=True).value == 0.0
    finally:
        loop.close()


def test_closed_secondary_event_loop_can_be_garbage_collected(device_access):
    async def read_on_secondary_loop():
        assert await read_value(device_access) == 0.0
        return weakref.ref(asyncio.get_running_loop())

    # While this loop is open, the global executor is not replaced by one of the secondary loop
    pending_proxy = get_device_proxy(device_access, green_mode=GreenMode.Asyncio, wait=False)
    main_loop = pending_proxy.get_loop()
    try:
        main_loop.run_until_complete(pending_proxy)
        loop_ref = asyncio.run(read_on_secondary_loop())
        gc.collect()
        assert loop_ref() is None
    finally:
        main_loop.close()


def test_event_callbacks_run_in_consecutive_event_loops(device_access):
    async def receive_pushed_value(value):
        received = asyncio.Event()

        async def callback(event):
            if not event.err and event.attr_value.value == value:
                received.set()

        proxy = await get_device_proxy(device_access, green_mode=GreenMode.Asyncio)
        event_id = await proxy.subscribe_event("value", EventType.CHANGE_EVENT, callback)
        try:
            await proxy.push_value(value)
            await asyncio.wait_for(received.wait(), EVENT_TIMEOUT)
        finally:
            await proxy.unsubscribe_event(event_id)

    asyncio.run(receive_pushed_value(1.0))
    asyncio.run(receive_pushed_value(2.0))


def test_events_after_their_event_loop_closed_are_dropped_with_one_warning(device_access, capfd):
    async def subscribe_without_unsubscribing():
        proxy = await get_device_proxy(device_access, green_mode=GreenMode.Asyncio)

        async def callback(event):
            pass

        await proxy.subscribe_event("value", EventType.CHANGE_EVENT, callback)
        return proxy

    stale_proxy = asyncio.run(subscribe_without_unsubscribing())

    pushed = []

    def record_pushed_value(event):
        if not event.err:
            pushed.append(event.attr_value.value)

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        proxy = DeviceProxy(device_access)
        # Callbacks of one event run in subscription order, so once this one
        # has seen a pushed value, the stale subscription has handled it too.
        proxy.subscribe_event("value", EventType.CHANGE_EVENT, record_pushed_value)
        proxy.push_value(1.0)
        proxy.push_value(2.0)
        deadline = time.monotonic() + EVENT_TIMEOUT
        while 2.0 not in pushed and time.monotonic() < deadline:
            time.sleep(0.01)
    del stale_proxy

    assert 2.0 in pushed
    assert len([w for w in caught if issubclass(w.category, PyTangoUserWarning)]) == 1
    assert not [w for w in caught if "never awaited" in str(w.message)]
    assert "Event loop is closed" not in capfd.readouterr().err
