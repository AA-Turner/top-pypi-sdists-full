//! Whole-frame DDP/OPC engine sharing owned banks and deadline UDP transport.
use crate::buffer::{Banks, Levels, NumericPolicy};
use crate::color::{Color, White};
use crate::destination::SocketDestination;
use crate::sender::Transport;
use crate::transport::{Datagram, DatagramTransport, send_error};
use pyo3::{
    exceptions::{PyOSError, PyOverflowError, PyRuntimeError, PyValueError},
    prelude::*,
    sync::MutexExt,
    types::{PyBytes, PyMemoryView},
};
use std::{
    io,
    net::SocketAddrV4,
    sync::Mutex,
    time::{Duration, Instant},
};

/// The data types of the DDP specification: bits 3-5 name the colors, and 3 in the
/// lower bits is eight bits for each channel.
const RGB: u8 = 0b00_001_011;
const RGBW: u8 = 0b00_011_011;

fn banks(count: usize, id: u8, color: Color) -> Result<Banks, &'static str> {
    let sent = color.sent_count(count)?;
    if sent == 0 || sent > u32::MAX as usize || id == 0 {
        return Err("invalid DDP channel count or destination ID");
    }
    let data_type = if color.white == White::None {
        RGB
    } else {
        RGBW
    };
    let mut templates = Vec::new();
    let mut spans = Vec::new();
    // 1440 bytes are whole LEDs, with three channels and with four.
    for start in (0..sent).step_by(1440) {
        let len = (sent - start).min(1440);
        let mut p = vec![0; 10 + len];
        p[0] = if start + len == sent { 0x41 } else { 0x40 };
        p[2] = data_type;
        p[3] = id;
        p[4..8].copy_from_slice(&(start as u32).to_be_bytes());
        p[8..10].copy_from_slice(&(len as u16).to_be_bytes());
        spans.push((templates.len(), start, 0, len));
        templates.push(p);
    }
    let levels = Levels::new(count, NumericPolicy::Wrap, color)?;
    Banks::with_levels(templates, spans, levels, 10)
}

struct State<T: DatagramTransport> {
    banks: Banks,
    transport: T,
    destination: SocketAddrV4,
    ddp: bool,
    sequence: u8,
    closed: bool,
    datagrams: u64,
    bytes: u64,
    errors: u64,
}
impl<T: DatagramTransport> State<T> {
    fn send(&mut self, kind: u8) -> io::Result<()> {
        self.banks
            .prepare(kind)
            .map_err(|e| io::Error::new(io::ErrorKind::InvalidInput, e))?;
        if self.ddp {
            self.sequence = self.sequence % 15 + 1;
            for packet in &mut self.banks.staging {
                packet[1] = self.sequence;
            }
        }
        let deadline = Instant::now() + Duration::from_millis(200);
        // Fixed stack descriptors avoid an allocation per frame.
        let mut accepted = 0;
        for chunk in self.banks.staging.chunks(1024) {
            let mut packets: [Datagram<'_>; 1024] = std::array::from_fn(|_| Datagram {
                bytes: &[],
                destination: self.destination,
            });
            for (descriptor, bytes) in packets.iter_mut().zip(chunk) {
                descriptor.bytes = bytes;
            }
            let result = self.transport.send_batch(&packets[..chunk.len()], deadline);
            match result {
                Ok(n) => {
                    accepted += n;
                    self.datagrams += n as u64;
                    self.bytes += chunk[..n].iter().map(|p| p.len() as u64).sum::<u64>();
                    if n != chunk.len() {
                        break;
                    }
                }
                Err(e) => {
                    self.errors += 1;
                    return Err(e);
                }
            }
        }
        if accepted != self.banks.staging.len() {
            self.errors += 1;
            return Err(io::Error::new(io::ErrorKind::TimedOut, "partial UDP frame"));
        }
        self.banks.commit();
        Ok(())
    }
}

#[pyclass]
pub struct PacketEngine {
    inner: Mutex<State<Transport>>,
}
#[pymethods]
impl PacketEngine {
    fn _test_hold_lock(
        &self,
        py: Python<'_>,
        gate: &crate::test_gate::TestLockGate,
    ) -> PyResult<()> {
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

    #[new]
    #[pyo3(signature=(protocol,count,destination,identifier,mode="socket",backend="batched",batch_size=64,override_destination=None,rgb_order="RGB",white_mode="None"))]
    #[allow(clippy::too_many_arguments)]
    fn new(
        protocol: &str,
        count: usize,
        destination: SocketDestination,
        identifier: u8,
        mode: &str,
        backend: &str,
        batch_size: usize,
        override_destination: Option<SocketDestination>,
        rgb_order: &str,
        white_mode: &str,
    ) -> PyResult<Self> {
        let color = Color::new(rgb_order, white_mode).map_err(PyValueError::new_err)?;
        let banks = match protocol {
            "ddp" => banks(count, identifier, color),
            "opc" => crate::opc::banks(count, identifier),
            _ => return Err(PyValueError::new_err("invalid protocol")),
        }
        .map_err(PyValueError::new_err)?;
        let mut destination = destination.ipv4("invalid IPv4 destination")?;
        if let Some(address) = override_destination {
            destination = address.ipv4("invalid override")?;
            if !destination.ip().is_loopback() {
                return Err(PyValueError::new_err("override must be loopback"));
            }
        }
        if destination.port() == 0
            || !["portable", "batched"].contains(&backend)
            || !(1..=1024).contains(&batch_size)
        {
            return Err(PyValueError::new_err("invalid transport settings"));
        }
        let transport =
            Transport::to_receiver(mode, destination, backend == "batched", batch_size)?;
        Ok(Self {
            inner: Mutex::new(State {
                banks,
                transport,
                destination,
                ddp: protocol == "ddp",
                sequence: 1,
                closed: false,
                datagrams: 0,
                bytes: 0,
                errors: 0,
            }),
        })
    }
    fn send(&self, py: Python<'_>, frame: &Bound<'_, PyAny>) -> PyResult<()> {
        let view = PyMemoryView::from(frame)?;
        let result = {
            let mut s = self
                .inner
                .lock_py_attached(py)
                .map_err(|_| PyOSError::new_err("engine lock poisoned"))?;
            if s.closed {
                return Err(PyRuntimeError::new_err("sender closed"));
            }
            let kind = s.banks.snapshot_input(py, &view)?;
            let s = &mut *s;
            py.detach(|| s.send(kind))
        };
        drop(view);
        result.map_err(|e| {
            if e.to_string() == "infinite channel level" {
                PyOverflowError::new_err(e.to_string())
            } else {
                send_error(e)
            }
        })
    }
    fn close(&self, py: Python<'_>) -> PyResult<()> {
        let mut s = self
            .inner
            .lock_py_attached(py)
            .map_err(|_| PyOSError::new_err("engine lock poisoned"))?;
        let s = &mut *s;
        py.detach(|| {
            s.transport.close();
            s.closed = true;
        });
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
    fn captures(&self, py: Python<'_>) -> PyResult<Vec<(Py<PyBytes>, String)>> {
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
            .map(|(p, d)| (PyBytes::new(py, &p).unbind(), d))
            .collect())
    }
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
    fn committed_copy(&self, py: Python<'_>) -> PyResult<Vec<Py<PyBytes>>> {
        let packets = self
            .inner
            .lock_py_attached(py)
            .map_err(|_| PyOSError::new_err("engine lock poisoned"))?
            .banks
            .committed
            .clone();
        Ok(packets
            .iter()
            .map(|p| PyBytes::new(py, p).unbind())
            .collect())
    }
}

#[cfg(test)]
#[path = "../tests/ddp.rs"]
mod tests;
