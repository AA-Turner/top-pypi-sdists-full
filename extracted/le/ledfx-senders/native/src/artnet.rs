//! Art-Net: ArtDmx packets of universes that several parts can share, and ArtSync.
//! Wire padding never changes the logical stride.
use crate::{
    color::{Color, White},
    destination::SocketDestination,
    original::Original,
    sender::Transport,
    transport::{
        Datagram, DatagramTransport, Destinations, MemoryTransport, SocketTransport, os_error,
    },
    universes::{Bank, Placement, Universe, Universes},
};
use pyo3::{
    exceptions::{PyOSError, PyRuntimeError, PyValueError},
    prelude::*,
    sync::MutexExt,
    types::{PyBytes, PyMemoryView},
};
use std::{
    io,
    net::SocketAddrV4,
    sync::{Arc, Mutex},
    time::{Duration, Instant},
};

/// Where the levels begin in an ArtDmx packet.
const LEVELS: usize = 18;

/// A packet of a universe without levels. It has at least two channels, and with `even`
/// an even number of them.
fn template(universe: u16, size: usize, even: bool) -> Vec<u8> {
    let wire = (size + usize::from(even && size % 2 == 1)).max(2);
    let mut p = vec![0; LEVELS + wire];
    p[..12].copy_from_slice(b"Art-Net\0\x00\x50\x00\x0e");
    p[14..16].copy_from_slice(&universe.to_le_bytes());
    p[16..18].copy_from_slice(&(wire as u16).to_be_bytes());
    p
}

/// One frame: the caller's levels as they came, and the bytes to send.
struct Frame {
    color: Color,
    input: Original,
    bytes: Vec<u8>,
    floats: Vec<f32>,
    doubles: Vec<f64>,
}
impl Frame {
    fn new(pixels: usize, color: Color) -> Self {
        let count = pixels * color.channels();
        Self {
            color,
            input: Original::default(),
            bytes: vec![0; count],
            floats: vec![0.0; count],
            doubles: vec![0.0; count],
        }
    }
    /// The bytes to send. `ready` says that the input is in color order, with white.
    fn convert(&mut self, ready: bool) -> Result<&[u8], &'static str> {
        if ready || (self.input.kind == 0 && self.color == Color::RGB) {
            return Ok(&self.input.bytes);
        }
        numeric(
            &self.input,
            self.color,
            &mut self.bytes,
            &mut self.floats,
            &mut self.doubles,
        )?;
        Ok(&self.bytes)
    }
}

fn numeric(
    input: &Original,
    color: Color,
    bytes: &mut [u8],
    floats: &mut [f32],
    doubles: &mut [f64],
) -> Result<(), &'static str> {
    let Color { order, white } = color;
    let width = color.channels();
    macro_rules! integers {
        ($values:expr) => {{
            for (rgb, out) in $values.chunks_exact(3).zip(bytes.chunks_exact_mut(width)) {
                let w = rgb[0].min(rgb[1]).min(rgb[2]);
                // Only the final low byte is observed: subtraction modulo any original
                // integer width has the same low eight bits, including signed overflow.
                for j in 0..3 {
                    out[j] = if white == White::Accurate {
                        (rgb[order[j]] as u8).wrapping_sub(w as u8)
                    } else {
                        rgb[order[j]] as u8
                    };
                }
                if width == 4 {
                    out[3] = if white == White::Zero { 0 } else { w as u8 };
                }
            }
        }};
    }
    macro_rules! floating {
        ($values:expr,$output:expr,$wrap:ident,$transform:ident) => {{
            if $values.iter().any(|v| !v.is_finite()) {
                return Err("nonfinite channel level");
            }
            crate::color::$transform($values, $output, order, white);
            if crate::convert::$wrap($output, bytes) {
                return Err("nonfinite channel level after RGBW arithmetic");
            }
        }};
    }
    match input.kind {
        0 => color.apply(&input.bytes, bytes),
        1 => floating!(&input.floats, floats, wrap_f32, f32),
        2 => floating!(&input.doubles, doubles, wrap_f64, f64),
        3 => integers!(&input.signed),
        4 => integers!(&input.unsigned),
        _ => return Err("invalid Art-Net numeric kind"),
    }
    Ok(())
}
/// Asks the receiver to show the universes it has got since the last one, all at once:
/// OpSync, protocol version 14, and two bytes without a meaning.
const ART_SYNC: &[u8; 14] = b"Art-Net\0\x00\x52\x00\x0e\x00\x00";

/// The sequence numbers of a universe go from 1 to 255, as 0 says that a packet has
/// none.
fn next_sequence(sequence: u8) -> u8 {
    sequence.checked_add(1).unwrap_or(1)
}

struct State<T: DatagramTransport> {
    /// The `sequence` of a universe is the number it was last sent with, or 0. Receivers
    /// look for late packets in one universe at a time, so each has its own.
    universes: Universes,
    transport: T,
    destination: SocketAddrV4,
    sync: bool,
    closed: bool,
    datagrams: u64,
    wire_bytes: u64,
    errors: u64,
    cleanup_error: Option<String>,
}
impl<T: DatagramTransport> State<T> {
    fn new(transport: T, destination: SocketAddrV4, sync: bool) -> Self {
        Self {
            universes: Universes::new(LEVELS),
            transport,
            destination,
            sync,
            closed: false,
            datagrams: 0,
            wire_bytes: 0,
            errors: 0,
            cleanup_error: None,
        }
    }
    fn add(
        &mut self,
        universe: usize,
        universe_size: usize,
        even: bool,
        placement: Placement,
    ) -> Result<usize, &'static str> {
        let count = placement.universes;
        if universe + count > 32768 {
            return Err("Art-Net channel layout exceeds universe 32767");
        }
        let first = universe as u16;
        let numbers = first..first + count as u16;
        // The other parts of a universe may need a longer packet, or an even one.
        let templates = numbers
            .clone()
            .map(|number| match self.universes.packet_size(number) {
                Some((length, others_even)) => {
                    let size = universe_size.max(length - LEVELS);
                    template(number, size, even || others_even)
                }
                None => template(number, universe_size, even),
            })
            .collect();
        let part =
            self.universes
                .add(first, placement, templates, &vec![self.destination; count])?;
        for universe in self.universes.all() {
            universe.even |= even && numbers.contains(&universe.number);
        }
        Ok(part)
    }
    /// Send one picture of all parts. One without a new frame shows its last.
    fn send(&mut self) -> io::Result<()> {
        self.universes.stage();
        // Also what a remove() that failed could not turn dark.
        self.show(Bank::Staging, |u| u.live() || u.left())?;
        self.universes.commit();
        Ok(())
    }
    /// Send the universes that `which` picks. Those without a part are dark then, and
    /// need no more packets.
    fn show(&mut self, bank: Bank, which: impl Fn(&Universe) -> bool) -> io::Result<()> {
        self.transmit(bank, which)?;
        for universe in self.universes.all() {
            universe.used &= universe.live();
        }
        Ok(())
    }
    /// Send the packets of the universes that `which` picks, and then an ArtSync if it
    /// is on.
    fn transmit(&mut self, bank: Bank, which: impl Fn(&Universe) -> bool) -> io::Result<()> {
        let deadline = Instant::now() + Duration::from_millis(200);
        let (universes, packets) = self.universes.packets(bank);
        for (universe, p) in universes.iter().zip(packets.iter_mut()) {
            p[12] = next_sequence(universe.sequence);
        }
        let mut picked = false;
        let mut next = 0;
        while next < packets.len() {
            let mut indices = [0usize; 1024];
            let mut datagrams: [Datagram<'_>; 1024] = std::array::from_fn(|_| Datagram {
                bytes: &[],
                destination: self.destination,
            });
            let mut count = 0;
            while next < packets.len() && count < 1024 {
                if which(&universes[next]) {
                    indices[count] = next;
                    datagrams[count].bytes = &packets[next];
                    count += 1;
                }
                next += 1;
            }
            if count == 0 {
                continue;
            }
            picked = true;
            match self.transport.send_batch(&datagrams[..count], deadline) {
                Ok(n) => {
                    for &i in &indices[..n] {
                        universes[i].sequence = packets[i][12];
                        universes[i].used = true;
                        self.wire_bytes += packets[i].len() as u64;
                    }
                    self.datagrams += n as u64;
                    if n != count {
                        self.errors += 1;
                        return Err(io::Error::new(io::ErrorKind::TimedOut, "partial UDP frame"));
                    }
                }
                Err(e) => {
                    self.errors += 1;
                    return Err(e);
                }
            }
        }
        if self.sync && picked {
            self.send_sync(deadline)?;
        }
        Ok(())
    }
    fn send_sync(&mut self, deadline: Instant) -> io::Result<()> {
        let sync = Datagram {
            bytes: ART_SYNC,
            destination: self.destination,
        };
        match self.transport.send_batch(&[sync], deadline) {
            Ok(1) => {
                self.datagrams += 1;
                self.wire_bytes += ART_SYNC.len() as u64;
                Ok(())
            }
            result => {
                self.errors += 1;
                Err(result.err().unwrap_or_else(|| {
                    io::Error::new(io::ErrorKind::TimedOut, "partial UDP frame")
                }))
            }
        }
    }
    /// Take a part out. Its channels go dark at once; the others keep the picture that
    /// went out last. If that fails, it gives the error, and the next send does it.
    fn remove(&mut self, part: usize) -> Option<String> {
        let numbers = self.universes.remove(part)?;
        if self.closed {
            return None;
        }
        let of_part = |u: &Universe| u.used && numbers.contains(&usize::from(u.number));
        self.show(Bank::Committed, |u| of_part(u) || u.left())
            .err()
            .map(|e| e.to_string())
    }
    fn close(&mut self, blackout: bool) {
        if self.closed {
            return;
        }
        if blackout {
            self.universes.clear();
            if let Err(e) = self.transmit(Bank::Staging, |u| u.taken() || u.left()) {
                self.cleanup_error = Some(e.to_string());
            }
        }
        self.transport.close();
        self.closed = true;
    }
}
/// One Art-Net output: a socket, and the universes that its parts share.
#[pyclass]
pub struct ArtNetEngine {
    inner: Arc<Mutex<State<Transport>>>,
}
/// The channels of one light in the universes of an `ArtNetEngine`.
#[pyclass]
pub struct ArtNetEnginePart {
    output: Arc<Mutex<State<Transport>>>,
    part: usize,
    frame: Mutex<Frame>,
    /// Channels in a frame of red, green and blue, and in one to send.
    count: usize,
    sent_count: usize,
}
#[pymethods]
impl ArtNetEnginePart {
    /// Put a frame into the next picture. Sends nothing.
    fn fill(&self, py: Python<'_>, frame: &Bound<'_, PyAny>, kind: u8) -> PyResult<()> {
        self.put(py, frame, kind, |_| Ok(()))
    }
    /// Put a frame into the next picture and send that, with no other call in between.
    fn send(&self, py: Python<'_>, frame: &Bound<'_, PyAny>, kind: u8) -> PyResult<()> {
        self.put(py, frame, kind, |state| state.send().map_err(os_error))
    }
    /// Take the part out: its channels go dark at once. Gives the error if that failed.
    fn remove(&self, py: Python<'_>) -> PyResult<Option<String>> {
        let mut state = self
            .output
            .lock_py_attached(py)
            .map_err(|_| PyOSError::new_err("engine lock poisoned"))?;
        let state = &mut *state;
        Ok(py.detach(|| state.remove(self.part)))
    }
}
impl ArtNetEnginePart {
    fn put(
        &self,
        py: Python<'_>,
        frame: &Bound<'_, PyAny>,
        kind: u8,
        then: impl FnOnce(&mut State<Transport>) -> PyResult<()> + Send,
    ) -> PyResult<()> {
        // Kind 6 is checked post-arithmetic u8 normalization for rare float formats.
        if kind > 4 && kind != 6 {
            return Err(PyValueError::new_err("invalid Art-Net numeric kind"));
        }
        let ready = kind == 6;
        let view = PyMemoryView::from(frame)?;
        let result = {
            let mut frame = self
                .frame
                .lock_py_attached(py)
                .map_err(|_| PyOSError::new_err("part lock poisoned"))?;
            let (kind, count) = if ready {
                (0, self.sent_count)
            } else {
                (kind, self.count)
            };
            frame.input.snapshot(py, &view, kind, count)?;
            let frame = &mut *frame;
            py.detach(|| {
                // Only the part is locked for the conversion, so the others go on.
                let bytes = frame.convert(ready).map_err(PyValueError::new_err)?;
                let mut state = self
                    .output
                    .lock()
                    .map_err(|_| PyOSError::new_err("engine lock poisoned"))?;
                if state.closed {
                    return Err(PyRuntimeError::new_err("sender closed"));
                }
                if !state.universes.fill(self.part, bytes) {
                    return Err(PyRuntimeError::new_err("part removed"));
                }
                then(&mut state)
            })
        };
        drop(view);
        result
    }
}
#[pymethods]
impl ArtNetEngine {
    #[new]
    #[pyo3(signature=(destination,broadcast,sync=false,mode="socket",backend="batched",batch_size=64,override_destination=None))]
    fn new(
        destination: SocketDestination,
        broadcast: bool,
        sync: bool,
        mode: &str,
        backend: &str,
        batch_size: usize,
        override_destination: Option<SocketDestination>,
    ) -> PyResult<Self> {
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
        let transport = match mode {
            "socket" => {
                // A broadcast has no one receiver to report gone.
                let destinations = if broadcast {
                    Destinations::Groups
                } else {
                    Destinations::Receiver(destination)
                };
                let t = SocketTransport::new(destinations, backend == "batched", batch_size)
                    .map_err(os_error)?;
                t.set_broadcast(broadcast).map_err(PyOSError::new_err)?;
                Transport::Socket(t)
            }
            "capture" | "discard" => Transport::Memory(MemoryTransport {
                capture: mode == "capture",
                packets: Vec::new(),
            }),
            _ => return Err(PyValueError::new_err("invalid transport mode")),
        };
        Ok(Self {
            inner: Arc::new(Mutex::new(State::new(transport, destination, sync))),
        })
    }
    /// Add a part. The caller has checked that no other part has its channels.
    #[allow(clippy::too_many_arguments)]
    fn add(
        &self,
        py: Python<'_>,
        pixels: usize,
        universe: usize,
        packet_size: usize,
        even_packet_size: bool,
        dmx_start_address: usize,
        pixels_per_device: usize,
        pre_amble: Vec<u8>,
        post_amble: Vec<u8>,
        rgb_order: &str,
        white_mode: &str,
    ) -> PyResult<ArtNetEnginePart> {
        if pixels == 0
            || pixels > 32768 * 512
            || universe >= 32768
            || !(1..=512).contains(&dmx_start_address)
        {
            return Err(PyValueError::new_err(
                "invalid Art-Net layout or exceeds universe 32767",
            ));
        }
        let color = Color::new(rgb_order, white_mode).map_err(PyValueError::new_err)?;
        let placement = Placement::new(
            pixels * 3,
            color,
            pixels_per_device,
            dmx_start_address - 1,
            packet_size,
            &pre_amble,
            &post_amble,
        )
        .map_err(PyValueError::new_err)?;
        let mut state = self
            .inner
            .lock_py_attached(py)
            .map_err(|_| PyOSError::new_err("engine lock poisoned"))?;
        if state.closed {
            return Err(PyRuntimeError::new_err("sender closed"));
        }
        let part = state
            .add(universe, packet_size, even_packet_size, placement)
            .map_err(PyValueError::new_err)?;
        Ok(ArtNetEnginePart {
            output: Arc::clone(&self.inner),
            part,
            count: pixels * 3,
            sent_count: pixels * color.channels(),
            frame: Mutex::new(Frame::new(pixels, color)),
        })
    }
    /// Send one picture of all parts.
    fn send(&self, py: Python<'_>) -> PyResult<()> {
        let result = {
            let mut state = self
                .inner
                .lock_py_attached(py)
                .map_err(|_| PyOSError::new_err("engine lock poisoned"))?;
            if state.closed {
                return Err(PyRuntimeError::new_err("sender closed"));
            }
            let state = &mut *state;
            py.detach(|| state.send())
        };
        result.map_err(os_error)
    }
    #[pyo3(signature=(blackout=true))]
    fn close(&self, py: Python<'_>, blackout: bool) -> PyResult<()> {
        let mut s = self
            .inner
            .lock_py_attached(py)
            .map_err(|_| PyOSError::new_err("engine lock poisoned"))?;
        let s = &mut *s;
        py.detach(|| s.close(blackout));
        Ok(())
    }
    fn cleanup_error(&self, py: Python<'_>) -> PyResult<Option<String>> {
        Ok(self
            .inner
            .lock_py_attached(py)
            .map_err(|_| PyOSError::new_err("engine lock poisoned"))?
            .cleanup_error
            .clone())
    }
    fn _test_broadcast(&self, py: Python<'_>) -> PyResult<bool> {
        let s = self
            .inner
            .lock_py_attached(py)
            .map_err(|_| PyOSError::new_err("engine lock poisoned"))?;
        match &s.transport {
            Transport::Socket(t) => t.broadcast().map_err(PyOSError::new_err),
            _ => Err(PyValueError::new_err("requires socket transport")),
        }
    }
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
        Ok((s.datagrams, s.wire_bytes, s.errors))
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
            .universes
            .packets(Bank::Committed)
            .1
            .to_vec();
        Ok(packets
            .iter()
            .map(|p| PyBytes::new(py, p).unbind())
            .collect())
    }
}

#[cfg(test)]
#[path = "../tests/artnet.rs"]
mod tests;
