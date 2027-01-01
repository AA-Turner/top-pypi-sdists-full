//! One synchronous state machine for recording, discard and real UDP backends.
use crate::transport::{
    Datagram, DatagramTransport, Destinations, MemoryTransport, SocketTransport, os_error,
};
use crate::universes::{Bank, Universe, Universes};
use pyo3::{PyResult, exceptions::PyValueError};
use std::{
    io,
    net::{Ipv4Addr, SocketAddrV4},
    time::{Duration, Instant},
};

pub enum Transport {
    Socket(SocketTransport),
    Memory(MemoryTransport),
}
impl Transport {
    /// A socket connected to one receiver, or memory: "capture" keeps the
    /// datagrams, "discard" drops them.
    pub fn to_receiver(
        mode: &str,
        receiver: SocketAddrV4,
        batched: bool,
        batch_size: usize,
    ) -> PyResult<Self> {
        match mode {
            "socket" => SocketTransport::new(Destinations::Receiver(receiver), batched, batch_size)
                .map(Self::Socket)
                .map_err(os_error),
            "capture" | "discard" => Ok(Self::Memory(MemoryTransport {
                capture: mode == "capture",
                packets: Vec::new(),
            })),
            _ => Err(PyValueError::new_err("invalid transport mode")),
        }
    }
}
impl DatagramTransport for Transport {
    fn send_batch(&mut self, p: &[Datagram<'_>], d: Instant) -> io::Result<usize> {
        match self {
            Self::Socket(t) => t.send_batch(p, d),
            Self::Memory(t) => t.send_batch(p, d),
        }
    }
    fn receive(&mut self, each: &mut dyn FnMut(&[u8])) -> io::Result<()> {
        match self {
            Self::Socket(t) => t.receive(each),
            Self::Memory(t) => t.receive(each),
        }
    }
    fn close(&mut self) {
        match self {
            Self::Socket(t) => t.close(),
            Self::Memory(t) => t.close(),
        }
    }
}
/// The sync packet's Synchronization Address, two bytes in network order.
const SYNC_ADDRESS: usize = 45;
const E131_PORT: u16 = 5568;
/// Where the levels begin in a data packet.
const LEVELS: usize = 126;

/// Where a frame's sync packet goes. A unicast sender sends it to its receiver,
/// after the data and on the same connected socket, so a host with no route to
/// the multicast groups still synchronizes it. ANSI E1.31-2018 §6.3.3.1 lets a
/// receiver ignore a sync packet sent to a multicast address that is not its
/// Synchronization Address's group; one sent to the receiver itself is not
/// such a packet. A multicast sender sends it to the group of the universe the
/// sync packet names, 239.255.<high byte>.<low byte>.
fn sync_destination(receiver: Option<SocketAddrV4>, sync: &[u8]) -> SocketAddrV4 {
    receiver.unwrap_or_else(|| {
        let [high, low] = [sync[SYNC_ADDRESS], sync[SYNC_ADDRESS + 1]];
        SocketAddrV4::new(Ipv4Addr::new(239, 255, high, low), E131_PORT)
    })
}
pub struct Sender<T: DatagramTransport> {
    pub universes: Universes,
    pub transport: T,
    pub closed: bool,
    sync_destination: SocketAddrV4,
    discovery_destination: SocketAddrV4,
    sync: Vec<u8>,
    /// The packets that name the universes of all parts.
    discovery: Vec<Vec<u8>>,
    sync_sequence: u8,
    native_clock: Box<dyn Fn() -> Instant + Send>,
    last_data: Option<f64>,
    last_discovery: Option<f64>,
    pub datagrams: u64,
    pub bytes: u64,
    pub errors: u64,
    pub cleanup_error: Option<String>,
}
impl<T: DatagramTransport> Sender<T> {
    /// To one receiver, or with None to the multicast groups. All goes to
    /// `override_destination` if there is one.
    pub fn new(
        transport: T,
        receiver: Option<SocketAddrV4>,
        sync: Vec<u8>,
        override_destination: Option<SocketAddrV4>,
    ) -> io::Result<Self> {
        if sync.len() != 49 {
            return Err(io::Error::new(
                io::ErrorKind::InvalidInput,
                "invalid sync template",
            ));
        }
        Ok(Self {
            native_clock: Box::new(Instant::now),
            universes: Universes::new(LEVELS),
            transport,
            closed: false,
            sync_destination: sync_destination(override_destination.or(receiver), &sync),
            discovery_destination: override_destination
                .unwrap_or_else(|| "239.255.250.214:5568".parse().unwrap()),
            sync,
            discovery: Vec::new(),
            sync_sequence: 0,
            last_data: None,
            last_discovery: None,
            datagrams: 0,
            bytes: 0,
            errors: 0,
            cleanup_error: None,
        })
    }
    pub fn set_discovery(&mut self, discovery: Vec<Vec<u8>>) -> Result<(), &'static str> {
        if discovery.is_empty() || discovery.len() > 128 || discovery.iter().any(|p| p.len() < 120)
        {
            return Err("invalid discovery packets");
        }
        self.discovery = discovery;
        Ok(())
    }
    /// Send the packets of the universes that `which` picks, and then a sync packet,
    /// unless they end their streams.
    fn transmit(
        &mut self,
        bank: Bank,
        termination: bool,
        deadline: Instant,
        which: impl Fn(&Universe) -> bool,
    ) -> io::Result<()> {
        let (universes, packets) = self.universes.packets(bank);
        for (universe, p) in universes.iter().zip(packets.iter_mut()) {
            p[111] = universe.sequence;
            p[112] = if termination { 0x40 } else { 0 };
        }
        // Bounded stack descriptors avoid per-frame heap allocation. Each
        // chunk remains borrowed from the bank until all accepted suffixes finish.
        let mut next = 0;
        while next < packets.len() {
            let mut indices = [0usize; 1024];
            let mut datagrams: [Datagram<'_>; 1024] = std::array::from_fn(|_| Datagram {
                bytes: &[],
                destination: self.sync_destination,
            });
            let mut count = 0;
            while next < packets.len() && count < 1024 {
                let i = next;
                next += 1;
                if !which(&universes[i]) {
                    continue;
                }
                indices[count] = i;
                datagrams[count] = Datagram {
                    bytes: &packets[i],
                    destination: universes[i].destination,
                };
                count += 1;
            }
            let mut offset = 0;
            while offset < count {
                if (self.native_clock)() >= deadline {
                    self.errors += 1;
                    return Err(io::Error::new(io::ErrorKind::TimedOut, "sender deadline"));
                }
                match self
                    .transport
                    .send_batch(&datagrams[offset..count], deadline)
                {
                    Ok(n) if n > 0 && n <= count - offset => {
                        for (d, &i) in datagrams[offset..offset + n]
                            .iter()
                            .zip(&indices[offset..offset + n])
                        {
                            self.datagrams += 1;
                            self.bytes += d.bytes.len() as u64;
                            universes[i].sequence = universes[i].sequence.wrapping_add(1);
                            universes[i].used = true;
                        }
                        offset += n;
                    }
                    Ok(_) => {
                        self.errors += 1;
                        return Err(io::Error::new(
                            io::ErrorKind::WriteZero,
                            "invalid accepted prefix",
                        ));
                    }
                    Err(e) => {
                        self.errors += 1;
                        return Err(e);
                    }
                }
            }
        }
        if termination {
            return Ok(());
        }
        match self.send_sync(deadline) {
            // A multicast sync is not frame data, and the data went out: the
            // failure is counted, not raised. A unicast sync goes to the
            // receiver on the data's socket, so its error is the receiver's,
            // and the OS reports that once: it fails the frame like the data.
            Err(_) if self.sync_destination.ip().is_multicast() => Ok(()),
            result => result,
        }
    }
    fn send_sync(&mut self, deadline: Instant) -> io::Result<()> {
        if (self.native_clock)() >= deadline {
            self.errors += 1;
            return Err(io::Error::new(io::ErrorKind::TimedOut, "sync deadline"));
        }
        self.sync[44] = self.sync_sequence;
        let d = Datagram {
            bytes: &self.sync,
            destination: self.sync_destination,
        };
        match self.transport.send_batch(&[d], deadline) {
            Ok(1) => {
                self.datagrams += 1;
                self.bytes += 49;
                self.sync_sequence = self.sync_sequence.wrapping_add(1);
                Ok(())
            }
            Ok(_) => {
                self.errors += 1;
                Err(io::Error::new(
                    io::ErrorKind::WriteZero,
                    "sync not accepted",
                ))
            }
            Err(e) => {
                self.errors += 1;
                Err(e)
            }
        }
    }
    /// Send universe discovery when it is due. Discovery goes only to its
    /// multicast group, and is not frame data, so it never fails a frame: a
    /// failure is counted in `errors` and tried again at the next interval.
    fn announce(&mut self, now: f64, deadline: Instant) {
        if self.last_discovery.is_some_and(|last| now - last < 10.0) {
            return;
        }
        self.last_discovery = Some(now);
        // send_discovery counts its failure, and nothing else can take it.
        let _ = self.send_discovery(deadline);
    }
    fn send_discovery(&mut self, deadline: Instant) -> io::Result<()> {
        let mut storage: [Datagram<'_>; 128] = std::array::from_fn(|_| Datagram {
            bytes: &[],
            destination: self.discovery_destination,
        });
        for (d, p) in storage.iter_mut().zip(&self.discovery) {
            *d = Datagram {
                bytes: p,
                destination: self.discovery_destination,
            };
        }
        let packets = &storage[..self.discovery.len()];
        let mut offset = 0;
        while offset < packets.len() {
            if (self.native_clock)() >= deadline {
                self.errors += 1;
                return Err(io::Error::new(
                    io::ErrorKind::TimedOut,
                    "discovery deadline",
                ));
            }
            match self.transport.send_batch(&packets[offset..], deadline) {
                Ok(n) if n > 0 && n <= packets.len() - offset => {
                    self.datagrams += n as u64;
                    self.bytes += packets[offset..offset + n]
                        .iter()
                        .map(|p| p.bytes.len() as u64)
                        .sum::<u64>();
                    offset += n;
                }
                Ok(_) => {
                    self.errors += 1;
                    return Err(io::Error::new(
                        io::ErrorKind::WriteZero,
                        "discovery not accepted",
                    ));
                }
                Err(e) => {
                    self.errors += 1;
                    return Err(e);
                }
            }
        }
        Ok(())
    }
    /// Send one picture of all parts. One without a new frame shows its last.
    pub fn send(&mut self, now: f64) -> io::Result<()> {
        // Also what a remove() that failed could not turn dark.
        let sending = |u: &Universe| u.live() || u.left();
        if !self.universes.all().iter().any(sending) {
            return Ok(());
        }
        self.universes.stage();
        let deadline = (self.native_clock)() + Duration::from_millis(200);
        self.transmit(Bank::Staging, false, deadline, sending)?;
        self.universes.commit();
        self.last_data = Some(now);
        self.end_left(deadline);
        Ok(())
    }
    pub fn service(&mut self, now: f64) -> io::Result<()> {
        // Maintenance never advertises or refreshes an uninitialized source.
        let sending = |u: &Universe| u.used && u.whole();
        if self.closed || !self.universes.all().iter().any(sending) {
            return Ok(());
        }
        let deadline = (self.native_clock)() + Duration::from_millis(200);
        self.announce(now, deadline);
        if self.last_data.is_none_or(|last| now - last >= 0.8) {
            self.transmit(Bank::Committed, false, deadline, sending)?;
            self.last_data = Some(now);
            self.end_left(deadline);
        }
        Ok(())
    }
    /// Take a part out. Its channels go dark at once; the others keep the picture that
    /// went out last. A universe without another part ends its stream. If that fails, it
    /// gives the error, and the next send or refresh does it.
    pub fn remove(&mut self, part: usize) -> Option<String> {
        let numbers = self.universes.remove(part)?;
        let dark = |u: &Universe| u.left() || u.used && numbers.contains(&usize::from(u.number));
        if self.closed || !self.universes.all().iter().any(dark) {
            return None;
        }
        let deadline = (self.native_clock)() + Duration::from_secs(1);
        self.transmit(Bank::Committed, false, deadline, dark)
            .and_then(|()| self.end(deadline, Universe::left))
            .err()
            .map(|e| e.to_string())
    }
    pub fn close(&mut self, blackout: bool, _now: f64) {
        if self.closed {
            return;
        }
        self.closed = true;
        let deadline = (self.native_clock)() + Duration::from_secs(1);
        let used = |u: &Universe| u.used;
        let mut result = Ok(());
        if blackout && self.universes.all().iter().any(used) {
            self.universes.clear();
            result = self.transmit(Bank::Committed, false, deadline, used);
        }
        let ended = self.end(deadline, used);
        self.cleanup_error = result.and(ended).err().map(|e| e.to_string());
        self.transport.close();
    }
    /// End the streams of the universes whose last part is gone, after they went dark.
    /// It isn't frame data, so a failure is counted, not raised: they stay `left`, and
    /// the next picture tries it again.
    fn end_left(&mut self, deadline: Instant) {
        let _ = self.end(deadline, Universe::left);
    }
    /// End the streams of the universes that `which` picks. Gives the first error.
    fn end(&mut self, deadline: Instant, which: impl Fn(&Universe) -> bool) -> io::Result<()> {
        let mut result = Ok(());
        if !self.universes.all().iter().any(&which) {
            return result;
        }
        for _ in 0..3 {
            if (self.native_clock)() >= deadline {
                let late = io::Error::new(io::ErrorKind::TimedOut, "shutdown deadline");
                result = result.and(Err(late));
                break;
            }
            result = result.and(self.transmit(Bank::Committed, true, deadline, &which));
        }
        if result.is_ok() {
            for universe in self.universes.all() {
                if which(universe) {
                    universe.used = false;
                }
            }
        }
        result
    }
}

#[cfg(test)]
#[path = "../tests/sender.rs"]
mod tests;
