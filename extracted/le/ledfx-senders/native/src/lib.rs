//! Native packet engine for the independent ledfx-senders distribution.
pub mod artnet;
pub mod buffer;
mod change_mask;
pub mod color;
mod convert;
pub mod ddp;
mod destination;
mod encoders;
mod hue;
mod lifx;
mod nanoleaf;
pub mod opc;
mod original;
mod osc;
mod osc_numeric;
mod realtime;
pub mod sender;
mod test_gate;
pub mod transport;
mod twinkly;
pub mod universes;
use crate::buffer::{Levels, NumericPolicy};
use crate::color::Color;
use crate::destination::SocketDestination;
use crate::sender::{Sender, Transport};
use crate::transport::{Destinations, MemoryTransport, SocketTransport, os_error, send_error};
use crate::universes::{Bank, Placement};
use pyo3::types::{PyDict, PyMemoryView};
use std::net::SocketAddrV4;

#[pyfunction]
fn engine_info(py: Python<'_>) -> PyResult<Bound<'_, PyDict>> {
    let info = PyDict::new(py);
    info.set_item("engine", "ledfx-e131")?;
    info.set_item("version", env!("CARGO_PKG_VERSION"))?;
    info.set_item("binding", "pyo3-0.29.2")?;
    info.set_item("compiler", env!("LEDFX_RUSTC_VERSION"))?;
    info.set_item("profile", env!("LEDFX_BUILD_PROFILE"))?;
    Ok(info)
}

// Every mutable bank, sequence and transport is behind the per-engine mutex.
// Exporter callbacks occur outside it; lock_py_attached cooperates with GC.
#[pymodule(gil_used = false)]
fn _native(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_class::<buffer::PacketBanks>()?;
    module.add_class::<Engine>()?;
    module.add_class::<EnginePart>()?;
    module.add_class::<ddp::PacketEngine>()?;
    module.add_class::<artnet::ArtNetEngine>()?;
    module.add_class::<artnet::ArtNetEnginePart>()?;
    module.add_class::<realtime::StatefulEngine>()?;
    module.add_class::<test_gate::TestLockGate>()?;
    module.add_class::<nanoleaf::NanoleafEngine>()?;
    module.add_class::<twinkly::TwinklyEngine>()?;
    module.add_class::<lifx::LifxEngine>()?;
    module.add_class::<encoders::RGBGather>()?;
    module.add_class::<hue::HueEngine>()?;
    module.add_function(wrap_pyfunction!(engine_info, module)?)?;
    module.add_function(wrap_pyfunction!(channel_spans, module)?)?;
    module.add_function(wrap_pyfunction!(encoders::encode_adalight, module)?)?;
    module.add_function(wrap_pyfunction!(encoders::encode_openrgb, module)?)?;
    module.add_function(wrap_pyfunction!(encoders::encode_hue, module)?)?;
    module.add_function(wrap_pyfunction!(encoders::encode_govee, module)?)?;
    module.add_function(wrap_pyfunction!(
        encoders::encode_nanoleaf_anim_data,
        module
    )?)?;
    Ok(())
}

use pyo3::{
    exceptions::{PyOSError, PyRuntimeError, PyValueError},
    prelude::*,
    sync::MutexExt,
};
use std::sync::{Arc, Mutex};

/// One sACN source: a socket, and the universes that its parts share.
#[pyclass]
pub struct Engine {
    inner: Arc<Mutex<Sender<Transport>>>,
    remap: Option<SocketAddrV4>,
}
/// The channels of one light in the universes of an `Engine`.
#[pyclass]
pub struct EnginePart {
    output: Arc<Mutex<Sender<Transport>>>,
    part: usize,
    levels: Mutex<Levels>,
}
/// The sockets an E1.31 engine needs. Unicast sends every universe and its
/// sync to one receiver, which its socket connects to; only discovery, which
/// is multicast by definition, still goes to its group, over a second socket.
/// Multicast and a broadcast have no one receiver. A loopback override takes
/// discovery too, so everything goes to the one receiver.
fn e131_destinations(
    receiver: Option<SocketAddrV4>,
    remap: Option<SocketAddrV4>,
    broadcast: bool,
) -> Destinations {
    match (remap, receiver) {
        (Some(remap), _) => Destinations::Receiver(remap),
        (None, Some(receiver)) if !broadcast => Destinations::ReceiverAndGroups(receiver),
        _ => Destinations::Groups,
    }
}
fn construct(
    receiver: Option<SocketDestination>,
    sync: Vec<u8>,
    broadcast: bool,
    mode: &str,
    backend: &str,
    batch_size: usize,
    override_destination: Option<SocketDestination>,
) -> PyResult<Engine> {
    let remap: Option<SocketAddrV4> = override_destination
        .map(|d| d.ipv4("invalid override destination"))
        .transpose()?;
    if remap.is_some_and(|a| !a.ip().is_loopback()) {
        return Err(PyValueError::new_err("override must be loopback"));
    }
    let receiver = receiver
        .map(|d| d.ipv4("invalid IPv4 destination"))
        .transpose()?;
    if batch_size == 0 || batch_size > 1024 {
        return Err(PyValueError::new_err("invalid batch size"));
    }
    if backend != "portable" && backend != "batched" {
        return Err(PyValueError::new_err("invalid backend"));
    }
    let transport = match mode {
        "socket" => {
            let socket = SocketTransport::new(
                e131_destinations(receiver, remap, broadcast),
                backend == "batched",
                batch_size,
            )
            .map_err(os_error)?;
            socket.set_broadcast(broadcast).map_err(os_error)?;
            Transport::Socket(socket)
        }
        "capture" | "discard" => Transport::Memory(MemoryTransport {
            capture: mode == "capture",
            packets: Vec::new(),
        }),
        _ => return Err(PyValueError::new_err("invalid transport mode")),
    };
    let sender = Sender::new(transport, receiver, sync, remap).map_err(PyOSError::new_err)?;
    Ok(Engine {
        inner: Arc::new(Mutex::new(sender)),
        remap,
    })
}
#[pymethods]
impl EnginePart {
    /// Put a frame into the next picture. Sends nothing.
    fn fill(&self, py: Python<'_>, frame: &Bound<'_, PyAny>) -> PyResult<()> {
        self.put(py, frame, |_| Ok(()))
    }
    /// Put a frame into the next picture and send that, with no other call in between.
    fn send(&self, py: Python<'_>, frame: &Bound<'_, PyAny>, now: f64) -> PyResult<()> {
        self.put(py, frame, |sender| sender.send(now).map_err(send_error))
    }
    /// Take the part out: its channels go dark at once. `discovery` names the
    /// universes that are left. Gives the error if the dark packets can't go out.
    fn remove(&self, py: Python<'_>, discovery: Vec<Vec<u8>>) -> PyResult<Option<String>> {
        let mut sender = self
            .output
            .lock_py_attached(py)
            .map_err(|_| PyOSError::new_err("engine lock poisoned"))?;
        let sender = &mut *sender;
        sender
            .set_discovery(discovery)
            .map_err(PyValueError::new_err)?;
        Ok(py.detach(|| sender.remove(self.part)))
    }
}
impl EnginePart {
    fn put(
        &self,
        py: Python<'_>,
        frame: &Bound<'_, PyAny>,
        then: impl FnOnce(&mut Sender<Transport>) -> PyResult<()> + Send,
    ) -> PyResult<()> {
        // Exporter callbacks run here, before any engine lock. Keep this owning
        // built-in view alive until after the guard drops, so typed PyBuffer
        // release during snapshot cannot release the original caller export.
        let view = PyMemoryView::from(frame)?;
        let result = {
            let mut levels = self
                .levels
                .lock_py_attached(py)
                .map_err(|_| PyOSError::new_err("part lock poisoned"))?;
            let kind = levels.snapshot(py, &view)?;
            let levels = &mut *levels;
            py.detach(|| {
                // Only the part is locked for the conversion, so the others go on.
                let bytes = levels.convert(kind).map_err(PyValueError::new_err)?;
                let mut sender = self
                    .output
                    .lock()
                    .map_err(|_| PyOSError::new_err("engine lock poisoned"))?;
                if sender.closed {
                    return Err(PyRuntimeError::new_err("sender closed"));
                }
                if !sender.universes.fill(self.part, bytes) {
                    return Err(PyRuntimeError::new_err("part removed"));
                }
                then(&mut sender)
            })
        };
        drop(view); // Attached exporter release may re-enter; mutex is free.
        result
    }
}
/// The runs of a frame's bytes in the universes of a layout, for `ChannelLayout`.
#[pyfunction]
#[allow(clippy::too_many_arguments)]
fn channel_spans(
    count: usize,
    rgb_order: &str,
    white_mode: &str,
    pixels_per_device: usize,
    channel_offset: usize,
    universe_size: usize,
    pre_amble: Vec<u8>,
    post_amble: Vec<u8>,
) -> PyResult<Vec<crate::buffer::Span>> {
    let color = Color::new(rgb_order, white_mode).map_err(PyValueError::new_err)?;
    let placement = Placement::new(
        count,
        color,
        pixels_per_device,
        channel_offset,
        universe_size,
        &pre_amble,
        &post_amble,
    )
    .map_err(PyValueError::new_err)?;
    Ok(placement.spans)
}
#[pymethods]
impl Engine {
    fn _test_hold_lock(&self, py: Python<'_>, gate: &test_gate::TestLockGate) -> PyResult<()> {
        let shared = std::sync::Arc::clone(&gate.shared);
        // Only Rust state is used detached. Drop the real engine guard before
        // reattaching even on timeout, so a broken GIL-held waiter cannot wedge
        // the diagnostic helper itself. No production path checks this gate.
        py.detach(|| {
            let guard = self
                .inner
                .try_lock()
                .map_err(|_| "engine must be idle before installing the test gate")?;
            let result = shared.hold();
            drop(guard);
            result
        })
        .map_err(PyRuntimeError::new_err)
    }

    fn _test_loopback_multicast(&self, py: Python<'_>) -> PyResult<()> {
        let sender = self
            .inner
            .lock_py_attached(py)
            .map_err(|_| PyOSError::new_err("engine lock poisoned"))?;
        match &sender.transport {
            Transport::Socket(transport) => {
                transport.loopback_multicast().map_err(PyOSError::new_err)
            }
            _ => Err(PyValueError::new_err("requires socket transport")),
        }
    }

    fn _test_broadcast(&self, py: Python<'_>) -> PyResult<bool> {
        let sender = self
            .inner
            .lock_py_attached(py)
            .map_err(|_| PyOSError::new_err("engine lock poisoned"))?;
        match &sender.transport {
            Transport::Socket(transport) => transport.broadcast().map_err(PyOSError::new_err),
            _ => Err(PyValueError::new_err("requires socket transport")),
        }
    }

    #[new]
    #[pyo3(signature=(destination,sync,broadcast=false))]
    fn new(
        destination: Option<SocketDestination>,
        sync: Vec<u8>,
        broadcast: bool,
    ) -> PyResult<Self> {
        construct(destination, sync, broadcast, "socket", "batched", 64, None)
    }
    #[staticmethod]
    #[pyo3(signature=(destination,sync,broadcast,mode,backend="batched",batch_size=64,override_destination=None))]
    fn _test_engine(
        destination: Option<SocketDestination>,
        sync: Vec<u8>,
        broadcast: bool,
        mode: &str,
        backend: &str,
        batch_size: usize,
        override_destination: Option<SocketDestination>,
    ) -> PyResult<Self> {
        construct(
            destination,
            sync,
            broadcast,
            mode,
            backend,
            batch_size,
            override_destination,
        )
    }
    /// Add a part: a packet template and a destination for each of its universes from
    /// `universe` on, and the discovery packets that name them with all others.
    // Mirrors setup-only binding arguments; grouping would obscure the public ABI.
    #[allow(clippy::too_many_arguments)]
    fn add(
        &self,
        py: Python<'_>,
        universe: u16,
        templates: Vec<Vec<u8>>,
        destinations: Vec<SocketDestination>,
        discovery: Vec<Vec<u8>>,
        count: usize,
        rgb_order: &str,
        white_mode: &str,
        pixels_per_device: usize,
        channel_offset: usize,
        universe_size: usize,
        pre_amble: Vec<u8>,
        post_amble: Vec<u8>,
    ) -> PyResult<EnginePart> {
        let color = Color::new(rgb_order, white_mode).map_err(PyValueError::new_err)?;
        let placement = Placement::new(
            count,
            color,
            pixels_per_device,
            channel_offset,
            universe_size,
            &pre_amble,
            &post_amble,
        )
        .map_err(PyValueError::new_err)?;
        if templates.iter().any(|p| p.len() != 638) {
            return Err(PyValueError::new_err("invalid E1.31 templates"));
        }
        let destinations = destinations
            .iter()
            .map(|d| Ok(self.remap.unwrap_or(d.ipv4("invalid IPv4 destination")?)))
            .collect::<PyResult<Vec<SocketAddrV4>>>()?;
        let levels =
            Levels::new(count, NumericPolicy::Strict, color).map_err(PyValueError::new_err)?;
        let mut sender = self
            .inner
            .lock_py_attached(py)
            .map_err(|_| PyOSError::new_err("engine lock poisoned"))?;
        if sender.closed {
            return Err(PyRuntimeError::new_err("sender closed"));
        }
        sender
            .set_discovery(discovery)
            .map_err(PyValueError::new_err)?;
        let part = sender
            .universes
            .add(universe, placement, templates, &destinations)
            .map_err(PyValueError::new_err)?;
        Ok(EnginePart {
            output: Arc::clone(&self.inner),
            part,
            levels: Mutex::new(levels),
        })
    }
    /// Send one picture of all parts.
    fn send(&self, py: Python<'_>, now: f64) -> PyResult<()> {
        let result = {
            let mut guard = self
                .inner
                .lock_py_attached(py)
                .map_err(|_| PyOSError::new_err("engine lock poisoned"))?;
            if guard.closed {
                return Err(PyRuntimeError::new_err("sender closed"));
            }
            let sender = &mut *guard;
            py.detach(|| sender.send(now))
        };
        result.map_err(send_error)
    }
    fn service(&self, py: Python<'_>, now: f64) -> PyResult<()> {
        let result = {
            let mut guard = self
                .inner
                .lock_py_attached(py)
                .map_err(|_| PyOSError::new_err("engine lock poisoned"))?;
            let sender = &mut *guard;
            py.detach(|| sender.service(now))
        };
        result.map_err(os_error)
    }
    fn close(&self, py: Python<'_>, blackout: bool, now: f64) -> PyResult<()> {
        let mut guard = self
            .inner
            .lock_py_attached(py)
            .map_err(|_| PyOSError::new_err("engine lock poisoned"))?;
        let sender = &mut *guard;
        py.detach(|| sender.close(blackout, now));
        Ok(())
    }
    #[getter]
    fn closed(&self, py: Python<'_>) -> PyResult<bool> {
        Ok(self
            .inner
            .lock_py_attached(py)
            .map_err(|_| PyOSError::new_err("engine lock poisoned"))?
            .closed)
    }
    fn counters(&self, py: Python<'_>) -> PyResult<(u64, u64, u64)> {
        let s = self
            .inner
            .lock_py_attached(py)
            .map_err(|_| PyOSError::new_err("engine lock poisoned"))?;
        Ok((s.datagrams, s.bytes, s.errors))
    }
    /// Backend, configured chunk size, syscall submissions and readiness waits.
    fn transport_info(&self, py: Python<'_>) -> PyResult<(String, usize, u64, u64)> {
        let s = self
            .inner
            .lock_py_attached(py)
            .map_err(|_| PyOSError::new_err("engine lock poisoned"))?;
        Ok(match &s.transport {
            Transport::Socket(t) => (
                if t.batched && cfg!(target_os = "linux") {
                    "batched"
                } else {
                    "portable"
                }
                .to_owned(),
                t.batch_size,
                t.syscalls.get(),
                t.readiness_waits.get(),
            ),
            Transport::Memory(t) => (
                if t.capture { "capture" } else { "discard" }.to_owned(),
                0,
                0,
                0,
            ),
        })
    }
    fn cleanup_error(&self, py: Python<'_>) -> PyResult<Option<String>> {
        Ok(self
            .inner
            .lock_py_attached(py)
            .map_err(|_| PyOSError::new_err("engine lock poisoned"))?
            .cleanup_error
            .clone())
    }
    fn captures(&self, py: Python<'_>) -> PyResult<Vec<(Py<pyo3::types::PyBytes>, String)>> {
        let packets = {
            let s = self
                .inner
                .lock_py_attached(py)
                .map_err(|_| PyOSError::new_err("engine lock poisoned"))?;
            match &s.transport {
                Transport::Memory(t) => t.packets.clone(),
                _ => Vec::new(),
            }
        };
        Ok(packets
            .into_iter()
            .map(|(p, d)| (pyo3::types::PyBytes::new(py, &p).unbind(), d))
            .collect())
    }
    fn committed_copy(&self, py: Python<'_>) -> PyResult<Vec<Py<pyo3::types::PyBytes>>> {
        let packets = {
            self.inner
                .lock_py_attached(py)
                .map_err(|_| PyOSError::new_err("engine lock poisoned"))?
                .universes
                .packets(Bank::Committed)
                .1
                .to_vec()
        };
        Ok(packets
            .iter()
            .map(|p| pyo3::types::PyBytes::new(py, p).unbind())
            .collect())
    }
}
