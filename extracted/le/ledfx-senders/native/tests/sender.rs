use super::*;
use crate::color::Color;
use crate::universes::Placement;
use std::collections::VecDeque;
use std::sync::{Arc, Mutex};
struct Script {
    steps: VecDeque<io::Result<usize>>,
    packets: Vec<Vec<u8>>,
    destinations: Vec<SocketAddrV4>,
    closed: bool,
    time: Option<Arc<Mutex<Instant>>>,
    /// A host with no route to the multicast groups: a send to one fails.
    no_multicast_route: bool,
}
impl DatagramTransport for Script {
    fn send_batch(&mut self, p: &[Datagram<'_>], _: Instant) -> io::Result<usize> {
        if let Some(t) = &self.time {
            *t.lock().unwrap() += Duration::from_millis(600);
        }
        if self.no_multicast_route && p.iter().any(|p| p.destination.ip().is_multicast()) {
            return Err(io::ErrorKind::NetworkUnreachable.into());
        }
        let n = self.steps.pop_front().unwrap_or(Ok(p.len()))?;
        self.packets
            .extend(p.iter().take(n).map(|p| p.bytes.to_vec()));
        self.destinations
            .extend(p.iter().take(n).map(|p| p.destination));
        Ok(n)
    }
    fn close(&mut self) {
        self.closed = true;
    }
}
const RECEIVER: &str = "127.0.0.1:5568";
const DISCOVERY_GROUP: &str = "239.255.250.214:5568";

/// A sync packet for the sync universe, as Python's sync_template builds it.
fn sync_packet(universe: u16) -> Vec<u8> {
    let mut sync = vec![0; 49];
    sync[45..47].copy_from_slice(&universe.to_be_bytes());
    sync
}
fn script() -> Script {
    Script {
        steps: VecDeque::new(),
        packets: vec![],
        destinations: vec![],
        closed: false,
        time: None,
        no_multicast_route: false,
    }
}
/// The channels from `first_channel` on, in universes of `size`.
fn placement(count: usize, first_channel: usize, size: usize) -> Placement {
    Placement::new(count, Color::RGB, 0, first_channel, size, &[], &[]).unwrap()
}
/// Add a part from `universe` on, with every universe to `receiver` or to its group.
fn add<T: DatagramTransport>(
    s: &mut Sender<T>,
    universe: u16,
    placement: Placement,
    receiver: Option<&str>,
) -> usize {
    let count = placement.universes;
    let destinations: Vec<_> = (universe..)
        .take(count)
        .map(|u| match receiver {
            Some(address) => address.parse().unwrap(),
            None => format!("239.255.{}.{}:5568", u >> 8, u & 255)
                .parse()
                .unwrap(),
        })
        .collect();
    s.set_discovery(vec![vec![0; 120]]).unwrap();
    s.universes
        .add(
            universe,
            placement,
            vec![vec![0; 638]; count],
            &destinations,
        )
        .unwrap()
}
/// Three universes with a channel each, part 0, with sync universe 63999.
fn sender_to(receiver: Option<&str>) -> Sender<Script> {
    let address = receiver.map(|a| a.parse().unwrap());
    let mut s = Sender::new(script(), address, sync_packet(63999), None).unwrap();
    add(&mut s, 1, placement(3, 0, 1), receiver);
    s
}
fn send(s: &mut Sender<Script>, bytes: &[u8], now: f64) -> io::Result<()> {
    assert!(s.universes.fill(0, bytes));
    s.send(now)
}
fn committed(s: &mut Sender<Script>) -> Vec<Vec<u8>> {
    s.universes.packets(Bank::Committed).1.to_vec()
}
/// A unicast sender: every universe to one receiver.
fn sender() -> Sender<Script> {
    sender_to(Some(RECEIVER))
}
/// A multicast sender: each universe to its own group.
fn multicast_sender() -> Sender<Script> {
    sender_to(None)
}
fn addresses(destinations: &[SocketAddrV4]) -> Vec<String> {
    destinations.iter().map(ToString::to_string).collect()
}
#[test]
fn prefixes_failure_preserves_commit_and_replays_committed() {
    for prefix in 0..=3 {
        let mut s = sender();
        send(&mut s, &[1, 2, 3], 0.0).unwrap();
        s.service(0.0).unwrap();
        let before = committed(&mut s);
        let counters = s.datagrams;
        s.transport.steps = if prefix == 0 {
            VecDeque::from([Err(io::Error::other("failed"))])
        } else {
            VecDeque::from([Ok(prefix), Err(io::Error::other("failed"))])
        };
        assert!(send(&mut s, &[9, 8, 7], 0.1).is_err());
        assert_eq!(committed(&mut s), before);
        assert_eq!(s.datagrams, counters + prefix as u64);
        s.transport.steps.clear();
        let start = s.transport.packets.len();
        s.service(1.0).unwrap();
        assert_eq!(s.transport.packets.len() - start, 4);
        for (i, p) in s.transport.packets[start..start + 3].iter().enumerate() {
            assert_eq!(p[111], if i < prefix { 2 } else { 1 });
            assert_eq!(p[126..], before[i][126..]);
        }
    }
}
#[test]
fn partial_first_frame_requires_only_used_termination() {
    let mut s = sender();
    s.transport.steps = VecDeque::from([Ok(1), Err(io::Error::other("fail"))]);
    assert!(send(&mut s, &[1, 2, 3], 0.0).is_err());
    let start = s.transport.packets.len();
    s.close(false, 0.0);
    assert_eq!(s.transport.packets.len() - start, 3);
    assert!(s.transport.packets[start..].iter().all(|p| p[112] == 0x40));
    assert!(s.transport.closed);
    s.close(true, 0.0);
    assert_eq!(s.transport.packets.len() - start, 3);
    s.service(100.0).unwrap();
}
#[test]
fn deadline_stops_shutdown_and_releases_transport() {
    let mut s = sender();
    send(&mut s, &[1, 2, 3], 0.0).unwrap();
    let time = Arc::new(Mutex::new(Instant::now()));
    let clock = time.clone();
    s.native_clock = Box::new(move || *clock.lock().unwrap());
    s.transport.time = Some(time);
    let start = s.datagrams;
    s.close(true, 0.0);
    assert!(s.datagrams - start <= 7);
    assert!(s.transport.closed);
}
#[test]
fn zero_progress_and_expired_deadline_are_errors() {
    let mut s = sender();
    s.transport.steps = VecDeque::from([Ok(0)]);
    assert!(send(&mut s, &[1, 2, 3], 0.0).is_err());
    assert_eq!(s.datagrams, 0);
    send(&mut s, &[1, 2, 3], 0.0).unwrap();
    let before = s.datagrams;
    let clock = Arc::new(Mutex::new(Instant::now()));
    let c = clock.clone();
    s.native_clock = Box::new(move || {
        let mut now = c.lock().unwrap();
        *now += Duration::from_secs(1);
        *now
    });
    // Discovery's missed deadline is counted; the refresh's fails service.
    assert!(s.service(1.0).is_err());
    assert_eq!(s.datagrams, before);
}

#[test]
fn discard_sender_does_not_allocate_after_setup() {
    let transport = Transport::Memory(MemoryTransport {
        capture: false,
        packets: vec![],
    });
    let mut sender = Sender::new(
        transport,
        Some(RECEIVER.parse().unwrap()),
        vec![0; 49],
        None,
    )
    .unwrap();
    // Two parts in all universes: one of them never has a new frame.
    let filled = add(&mut sender, 1, placement(2049, 0, 1), Some(RECEIVER));
    let idle = add(&mut sender, 3000, placement(400, 2, 512), Some(RECEIVER));
    sender.universes.fill(idle, &[7; 400]);
    let bytes = vec![5; 2049];
    let before = crate::buffer::test_allocation_count();
    for i in 0..100 {
        sender.universes.fill(filled, &bytes);
        sender.send(i as f64).unwrap();
        sender.service(i as f64).unwrap();
    }
    assert_eq!(crate::buffer::test_allocation_count(), before);
}

#[test]
fn no_discovery_or_refresh_without_complete_first_frame() {
    for prefix in [1, 3] {
        let mut sender = sender();
        sender.service(100.0).unwrap();
        assert!(sender.transport.packets.is_empty());
        sender.transport.steps = VecDeque::from([Ok(prefix), Err(io::Error::other("failure"))]);
        assert!(send(&mut sender, &[1, 2, 3], 0.0).is_err());
        assert!(sender.last_data.is_none());
        let before = sender.datagrams;
        sender.service(100.0).unwrap();
        assert_eq!(sender.datagrams, before);
        assert_eq!(sender.transport.packets.len(), prefix);
        sender.transport.steps.clear();
        let start = sender.transport.packets.len();
        send(&mut sender, &[1, 2, 3], 100.0).unwrap();
        assert_eq!(
            sender.transport.packets[start..]
                .iter()
                .map(Vec::len)
                .collect::<Vec<_>>(),
            vec![638, 638, 638, 49]
        );
        sender.service(100.0).unwrap();
        assert_eq!(sender.transport.packets.last().unwrap().len(), 120);
    }
}

#[test]
fn unicast_sync_goes_to_the_receiver() {
    let mut s = sender();
    send(&mut s, &[1, 2, 3], 0.0).unwrap();
    assert_eq!(addresses(&s.transport.destinations), vec![RECEIVER; 4]);
    assert_eq!(s.transport.packets[3].len(), 49);
}
#[test]
fn multicast_sync_goes_to_the_sync_universes_group() {
    let mut s = multicast_sender();
    send(&mut s, &[1, 2, 3], 0.0).unwrap();
    assert_eq!(
        addresses(&s.transport.destinations),
        vec![
            "239.255.0.1:5568",
            "239.255.0.2:5568",
            "239.255.0.3:5568",
            "239.255.249.255:5568",
        ]
    );
    let mut s = multicast_sender();
    s.sync_destination = sync_destination(None, &sync_packet(1));
    send(&mut s, &[1, 2, 3], 0.0).unwrap();
    assert_eq!(s.transport.destinations[3].to_string(), "239.255.0.1:5568");
}
#[test]
fn unicast_without_a_multicast_route_sends_every_frame() {
    let mut s = sender();
    s.transport.no_multicast_route = true;
    for frame in 0..3 {
        send(&mut s, &[1, 2, 3], f64::from(frame)).unwrap();
    }
    assert_eq!(addresses(&s.transport.destinations), vec![RECEIVER; 12]);
    assert_eq!(s.errors, 0);
}
#[test]
fn failed_discovery_never_fails_service_and_waits_its_interval() {
    let mut s = sender();
    send(&mut s, &[1, 2, 3], 0.0).unwrap();
    s.transport.no_multicast_route = true;
    let sent = s.transport.destinations.len();
    // Discovery fails, and the refresh that is due still goes out.
    s.service(1.0).unwrap();
    assert_eq!(s.errors, 1);
    assert_eq!(
        addresses(&s.transport.destinations[sent..]),
        vec![RECEIVER; 4]
    );
    // Discovery is tried again after its ten seconds, not on every service.
    s.transport.no_multicast_route = false;
    let discovered = |s: &Sender<Script>| {
        s.transport
            .destinations
            .iter()
            .any(|d| d.to_string() == DISCOVERY_GROUP)
    };
    s.service(1.5).unwrap();
    assert!(!discovered(&s));
    s.service(11.0).unwrap();
    assert!(discovered(&s));
    assert_eq!(s.errors, 1);
}
#[test]
fn multicast_discovery_that_cannot_go_out_is_counted_not_raised() {
    let mut s = multicast_sender();
    send(&mut s, &[1, 2, 3], 0.0).unwrap();
    s.transport.steps = VecDeque::from([Err(io::ErrorKind::NetworkUnreachable.into())]);
    s.service(0.0).unwrap();
    assert_eq!(s.errors, 1);
}
#[test]
fn multicast_data_that_cannot_go_out_fails_the_frame() {
    let mut s = multicast_sender();
    s.transport.no_multicast_route = true;
    let error = send(&mut s, &[1, 2, 3], 0.0).unwrap_err();
    assert_eq!(error.kind(), io::ErrorKind::NetworkUnreachable);
    assert!(s.last_data.is_none());
}
#[test]
fn multicast_sync_that_cannot_go_out_is_counted_not_raised() {
    let mut s = multicast_sender();
    s.transport.steps = VecDeque::from([Ok(3), Err(io::ErrorKind::NetworkUnreachable.into())]);
    send(&mut s, &[1, 2, 3], 0.0).unwrap();
    assert!(s.last_data.is_some());
    assert_eq!(s.errors, 1);
    // The sync that did not go out keeps its sequence number for the next.
    send(&mut s, &[1, 2, 3], 0.1).unwrap();
    assert_eq!(s.transport.packets.last().unwrap()[44], 0);
}
#[test]
fn unicast_sync_that_cannot_go_out_fails_the_frame() {
    // Sync shares the receiver's connected socket: its error is the receiver's.
    let mut s = sender();
    s.transport.steps = VecDeque::from([Ok(3), Err(io::ErrorKind::ConnectionRefused.into())]);
    let error = send(&mut s, &[1, 2, 3], 0.0).unwrap_err();
    assert_eq!(error.kind(), io::ErrorKind::ConnectionRefused);
}

/// What went out since `start`: the universe's channel 1 and 2, or None for a sync.
fn shown(s: &Sender<Script>, start: usize) -> Vec<Option<[u8; 2]>> {
    s.transport.packets[start..]
        .iter()
        .map(|p| (p.len() == 638).then(|| [p[126], p[127]]))
        .collect()
}
#[test]
fn a_removed_part_goes_dark_and_the_others_keep_the_picture_that_went_out() {
    let mut s = Sender::new(script(), None, sync_packet(63999), None).unwrap();
    // Universe 1 has both parts, universe 2 only the second.
    let first = add(&mut s, 1, placement(1, 0, 2), None);
    let second = add(&mut s, 1, placement(3, 1, 2), None);
    s.universes.fill(first, &[1]);
    s.universes.fill(second, &[2, 3, 4]);
    s.send(0.0).unwrap();
    assert_eq!(shown(&s, 0), vec![Some([1, 2]), Some([3, 4]), None]);
    // A new frame that waits for the next picture does not go out early.
    s.universes.fill(first, &[9]);
    let start = s.transport.packets.len();
    s.remove(second);
    let packets = &s.transport.packets[start..];
    assert_eq!(shown(&s, start)[..3], [Some([1, 0]), Some([0, 0]), None]);
    // Only universe 2 ends its stream.
    assert_eq!(packets.len(), 6);
    assert!(packets[3..].iter().all(|p| p[112] == 0x40));
    let ended = &s.transport.destinations[start + 3..];
    assert_eq!(addresses(ended), vec!["239.255.0.2:5568"; 3]);
    let start = s.transport.packets.len();
    s.send(0.1).unwrap();
    s.service(1.0).unwrap();
    let levels = shown(&s, start);
    assert_eq!(levels[..2], [Some([9, 0]), None]);
    assert!(!levels.contains(&Some([0, 0])));
    // Back again, universe 2 goes on counting.
    let again = add(&mut s, 2, placement(1, 0, 2), None);
    s.universes.fill(again, &[6]);
    let start = s.transport.packets.len();
    s.send(1.1).unwrap();
    let numbers: Vec<u8> = s.transport.packets[start..start + 2]
        .iter()
        .map(|p| p[111])
        .collect();
    assert_eq!(numbers, vec![4, 5]);
}
#[test]
fn what_a_failed_removal_leaves_lit_goes_dark_with_the_next_packets() {
    let failed = || -> io::Result<usize> { Err(io::ErrorKind::HostUnreachable.into()) };
    // The data, the sync or the end of the streams fails.
    for accepted in [vec![], vec![1], vec![3], vec![3, 1], vec![3, 1, 3]] {
        for by_service in [false, true] {
            let mut s = sender();
            send(&mut s, &[1, 2, 3], 0.0).unwrap();
            s.transport.steps = accepted.iter().map(|&n| Ok(n)).chain([failed()]).collect();
            assert!(s.remove(0).is_some());
            assert!(!s.universes.fill(0, &[1, 2, 3]));
            let start = s.transport.packets.len();
            if by_service {
                s.service(1.0).unwrap();
            } else {
                s.send(1.0).unwrap();
            }
            let data: Vec<_> = s.transport.packets[start..]
                .iter()
                .filter(|p| p.len() == 638)
                .collect();
            assert_eq!(data.len(), 12);
            assert!(data.iter().all(|p| p[126..].iter().all(|b| *b == 0)));
            assert!(data[..3].iter().all(|p| p[112] == 0));
            assert!(data[3..].iter().all(|p| p[112] == 0x40));
            let start = s.transport.packets.len();
            s.send(2.0).unwrap();
            s.service(20.0).unwrap();
            assert!(s.remove(0).is_none());
            s.close(true, 21.0);
            assert_eq!(s.transport.packets.len(), start);
            assert!(s.cleanup_error.is_none());
        }
    }
}
#[test]
fn closing_darkens_what_a_failed_removal_left_lit() {
    let mut s = sender();
    send(&mut s, &[1, 2, 3], 0.0).unwrap();
    s.transport.steps = VecDeque::from([Err(io::ErrorKind::HostUnreachable.into())]);
    assert!(s.remove(0).is_some());
    let start = s.transport.packets.len();
    s.close(true, 1.0);
    assert_eq!(
        shown(&s, start)[..4],
        [Some([0, 0]), Some([0, 0]), Some([0, 0]), None]
    );
    assert_eq!(s.transport.packets.len() - start, 13);
}
#[test]
fn a_new_part_is_never_black_after_a_first_picture_that_failed() {
    let fail_after_one = || VecDeque::from([Ok(1), Err(io::Error::other("failed"))]);
    let mut s = Sender::new(script(), None, sync_packet(63999), None).unwrap();
    // Universe 1 has the first two parts, universe 2 the second, universe 9 the third.
    let first = add(&mut s, 1, placement(1, 0, 2), None);
    let third = add(&mut s, 9, placement(1, 0, 2), None);
    s.universes.fill(first, &[1]);
    s.universes.fill(third, &[5]);
    s.send(0.0).unwrap();
    s.service(0.0).unwrap(); // Discovery is out of the way.
    let second = add(&mut s, 1, placement(3, 1, 2), None);
    s.universes.fill(second, &[2, 3, 4]);
    s.transport.steps = fail_after_one();
    assert!(s.send(0.1).is_err());
    // The last picture has no second part, so only universe 9 is sent again.
    let start = s.transport.packets.len();
    s.service(1.0).unwrap();
    assert_eq!(shown(&s, start), [Some([5, 0]), None]);
    // A new frame of one part, and the frame that failed of the other.
    let start = s.transport.packets.len();
    s.universes.fill(first, &[7]);
    s.send(1.1).unwrap();
    let picture = [Some([7, 2]), Some([3, 4]), Some([5, 0]), None];
    assert_eq!(shown(&s, start), picture);
    let start = s.transport.packets.len();
    s.service(2.0).unwrap();
    assert_eq!(shown(&s, start), picture);
    // Removed right after a picture that failed: the rest is as it last was whole.
    s.universes.fill(first, &[8]);
    s.transport.steps = fail_after_one();
    assert!(s.send(2.1).is_err());
    let start = s.transport.packets.len();
    assert_eq!(s.remove(second), None);
    assert_eq!(shown(&s, start)[..3], [Some([7, 0]), Some([0, 0]), None]);
    for refresh in [false, true] {
        let start = s.transport.packets.len();
        if refresh {
            s.service(3.1).unwrap();
        } else {
            s.send(2.2).unwrap();
        }
        assert_eq!(shown(&s, start), [Some([8, 0]), Some([5, 0]), None]);
    }
}
