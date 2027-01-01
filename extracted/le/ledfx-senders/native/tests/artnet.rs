use super::*;
use crate::universes::{scatter, short_copy};
use std::hint::black_box;
#[test]
fn logical_stride_does_not_include_wire_padding() {
    let mut s = State::new(probe(), "127.0.0.1:6454".parse().unwrap(), false);
    let place = || Placement::new(3, Color::RGB, 0, 0, 1, &[], &[]).unwrap();
    let part = s.add(32765, 1, true, place()).unwrap();
    s.universes.fill(part, &[11, 22, 33]);
    s.send().unwrap();
    assert_eq!(s.transport.packets.len(), 3);
    for (i, p) in s.transport.packets.iter().enumerate() {
        assert_eq!(&p[18..], &[(i as u8 + 1) * 11, 0]);
        assert_eq!(u16::from_le_bytes([p[14], p[15]]), 32765 + i as u16);
    }
    assert!(s.add(32766, 1, true, place()).is_err());
}

struct Probe {
    prefix: usize,
    fail: bool,
    closed: bool,
    deadlines: Vec<Instant>,
    packets: Vec<Vec<u8>>,
}
impl DatagramTransport for Probe {
    fn send_batch(&mut self, packets: &[Datagram<'_>], deadline: Instant) -> io::Result<usize> {
        self.deadlines.push(deadline);
        if self.fail {
            return Err(io::Error::new(io::ErrorKind::WouldBlock, "injected"));
        }
        let n = packets.len().min(self.prefix);
        self.packets
            .extend(packets[..n].iter().map(|p| p.bytes.to_vec()));
        Ok(n)
    }
    fn close(&mut self) {
        self.closed = true;
    }
}
fn probe() -> Probe {
    Probe {
        prefix: 1024,
        fail: false,
        closed: false,
        deadlines: Vec::new(),
        packets: Vec::new(),
    }
}
fn accurate() -> Color {
    Color::new("RGB", "Accurate").unwrap()
}
/// One part of `pixels` LEDs with white, and its frame.
fn state<T: DatagramTransport>(pixels: usize, transport: T) -> (State<T>, Frame) {
    let mut s = State::new(transport, "127.0.0.1:6454".parse().unwrap(), false);
    let placement = Placement::new(pixels * 3, accurate(), 0, 0, 510, &[], &[]).unwrap();
    s.add(0, 510, true, placement).unwrap();
    let mut frame = Frame::new(pixels, accurate());
    frame.input.bytes = vec![31; pixels * 3];
    (s, frame)
}
fn send<T: DatagramTransport>(s: &mut State<T>, frame: &mut Frame) -> io::Result<()> {
    assert!(s.universes.fill(0, frame.convert(false).unwrap()));
    s.send()
}
fn sequences<T: DatagramTransport>(s: &mut State<T>) -> Vec<u8> {
    s.universes.all().iter().map(|u| u.sequence).collect()
}
fn committed<T: DatagramTransport>(s: &mut State<T>) -> Vec<Vec<u8>> {
    s.universes.packets(Bank::Committed).1.to_vec()
}
fn discard() -> MemoryTransport {
    MemoryTransport {
        capture: false,
        packets: Vec::new(),
    }
}
#[test]
fn accepted_prefix_sequence_atomic_commit_and_blackout_failure() {
    let (mut s, mut frame) = state(400, probe());
    s.transport.prefix = 2;
    assert!(send(&mut s, &mut frame).is_err());
    assert_eq!((sequences(&mut s), s.datagrams), (vec![1, 1, 0, 0], 2));
    assert_eq!(committed(&mut s)[0][21], 0);
    s.transport.fail = true;
    assert!(send(&mut s, &mut frame).is_err());
    assert_eq!(sequences(&mut s), [1, 1, 0, 0]);
    s.transport.fail = false;
    s.transport.prefix = 1024;
    send(&mut s, &mut frame).unwrap();
    assert_eq!(sequences(&mut s), [2, 2, 1, 1]);
    assert_eq!(committed(&mut s)[0][12], 2);
    assert_eq!(committed(&mut s)[0][21], 31);
    s.transport.fail = true;
    s.close(true);
    assert!(s.closed && s.transport.closed && s.cleanup_error.is_some());
    let calls = s.transport.deadlines.len();
    s.close(true);
    assert_eq!(s.transport.deadlines.len(), calls);
}
#[test]
fn an_art_sync_only_follows_a_whole_frame_and_its_failure_fails_the_frame() {
    let (mut s, mut frame) = state(400, probe());
    s.sync = true;
    s.transport.prefix = 2;
    assert!(send(&mut s, &mut frame).is_err());
    assert!(s.transport.packets.iter().all(|p| p != ART_SYNC));
    s.transport.prefix = 1024;
    send(&mut s, &mut frame).unwrap();
    assert_eq!(s.transport.packets.last().unwrap(), ART_SYNC);
    let deadlines = &s.transport.deadlines;
    assert_eq!(
        deadlines[deadlines.len() - 2],
        deadlines[deadlines.len() - 1]
    );
    let before = committed(&mut s);
    frame.input.bytes.fill(9);
    s.transport.fail = true;
    assert!(s.send_sync(Instant::now()).is_err());
    assert!(send(&mut s, &mut frame).is_err());
    assert_eq!(committed(&mut s), before);
}
#[test]
fn a_picture_that_failed_goes_out_whole_with_the_next() {
    let (mut s, mut frame) = state(400, probe());
    // A second light, in the last of the four universes.
    let place = Placement::new(3, Color::RGB, 0, 400, 510, &[], &[]).unwrap();
    let other = s.add(3, 510, true, place).unwrap();
    s.universes.fill(other, &[7; 3]);
    s.transport.prefix = 2;
    assert!(send(&mut s, &mut frame).is_err());
    s.transport.prefix = 1024;
    frame.input.bytes.fill(9);
    let start = s.transport.packets.len();
    send(&mut s, &mut frame).unwrap();
    // Accurate white takes the 9 out of red, green and blue.
    let levels = |p: &Vec<u8>| [p[18 + 3], p[18 + 400]];
    assert_eq!(levels(&s.transport.packets[start]), [9, 0]);
    // The last universe begins in the middle of an LED.
    assert_eq!(s.transport.packets[start + 3][18 + 1], 9);
    assert_eq!(s.transport.packets[start + 3][18 + 400..18 + 403], [7; 3]);
    s.transport.fail = true;
    assert!(s.remove(other).is_some());
    s.transport.fail = false;
    let start = s.transport.packets.len();
    s.send().unwrap();
    assert_eq!(s.transport.packets.len() - start, 4);
    assert_eq!(s.transport.packets[start + 3][18 + 1], 9);
    assert_eq!(s.transport.packets[start + 3][18 + 400..18 + 403], [0; 3]);
}
#[test]
fn what_a_failed_removal_leaves_lit_goes_dark_with_the_next_packets() {
    for prefix in 0..4 {
        for closing in [false, true] {
            let (mut s, mut frame) = state(400, probe());
            send(&mut s, &mut frame).unwrap();
            s.transport.prefix = prefix;
            assert!(s.remove(0).is_some());
            s.transport.prefix = 1024;
            for expected in [4, 0] {
                let start = s.transport.packets.len();
                if closing {
                    s.close(true);
                } else {
                    s.send().unwrap();
                }
                let packets = &s.transport.packets[start..];
                assert_eq!(packets.len(), expected);
                assert!(packets.iter().all(|p| p[18..].iter().all(|b| *b == 0)));
            }
            assert_eq!(s.remove(0), None);
            assert_eq!(s.cleanup_error, None);
        }
    }
}
#[test]
fn frame_and_cleanup_each_use_one_total_budget() {
    let (mut s, mut frame) = state(140_000, probe());
    send(&mut s, &mut frame).unwrap();
    assert_eq!(s.transport.deadlines.len(), 2);
    assert_eq!(s.transport.deadlines[0], s.transport.deadlines[1]);
    s.close(true);
    assert_eq!(s.transport.deadlines.len(), 4);
    assert_eq!(s.transport.deadlines[2], s.transport.deadlines[3]);
    assert!(s.transport.deadlines[2] > s.transport.deadlines[0]);
    assert!(
        s.transport.packets[s.transport.packets.len() / 2..]
            .iter()
            .all(|p| p[18..].iter().all(|b| *b == 0))
    );
}
#[test]
fn warm_native_transform_and_pack_allocate_nothing() {
    let (mut s, mut frame) = state(50_000, discard());
    frame.input.kind = 2;
    frame.input.doubles = vec![3.5; 150_000];
    // A second part, in the last universe, never has a new frame.
    let last = (200_000 - 1) / 510;
    let idle = Placement::new(3, Color::RGB, 0, 400, 510, &[], &[]).unwrap();
    let idle = s.add(last, 510, true, idle).unwrap();
    s.universes.fill(idle, &[7; 3]);
    send(&mut s, &mut frame).unwrap();
    let before = crate::buffer::test_allocation_count();
    for _ in 0..10 {
        send(&mut s, &mut frame).unwrap();
    }
    assert_eq!(crate::buffer::test_allocation_count(), before);
}
#[test]
#[ignore]
fn benchmark_artnet_stages() {
    use std::hint::black_box;
    for pixels in [170, 50_000] {
        for kind in [0, 1, 2] {
            for grouped in [false, true] {
                let (mut s, mut frame) = state(pixels, discard());
                if grouped {
                    s.universes.remove(0);
                    let color = Color::new("BRG", "Accurate").unwrap();
                    let (before, after) = (&[255, 128], &[64]);
                    let place = Placement::new(pixels * 3, color, 7, 8, 512, before, after);
                    s.add(0, 512, true, place.unwrap()).unwrap();
                    frame = Frame::new(pixels, color);
                }
                let part = usize::from(grouped);
                frame.input.kind = kind;
                frame.input.bytes = vec![31; pixels * 3];
                frame.input.floats = vec![37.75; pixels * 3];
                frame.input.doubles = vec![37.75; pixels * 3];
                let n = if pixels == 170 { 20000 } else { 200 };
                for trial in 0..5 {
                    let start = Instant::now();
                    for _ in 0..n {
                        black_box(black_box(&mut frame).convert(false).unwrap());
                    }
                    let numeric_ns = start.elapsed().as_nanos() / n;
                    let bytes = frame.convert(false).unwrap();
                    let start = Instant::now();
                    for _ in 0..n {
                        s.universes.fill(part, black_box(bytes));
                    }
                    let pack_ns = start.elapsed().as_nanos() / n;
                    let start = Instant::now();
                    for _ in 0..n {
                        s.universes.fill(part, frame.convert(false).unwrap());
                        s.send().unwrap();
                    }
                    println!(
                        "artnet-stage grouped={grouped} pixels={pixels} kind={kind} trial={trial} numeric_ns={numeric_ns} pack_ns={pack_ns} discard_ns={}",
                        start.elapsed().as_nanos() / n
                    );
                }
            }
        }
    }
}

/// Spans of whole groups, and packets with room for them.
fn grouped(pixels: usize, start: usize, size: usize, group: usize) -> (Placement, Vec<Vec<u8>>) {
    let color = Color::new("BRG", "Accurate").unwrap();
    let (before, after) = (&[255, 128], &[64]);
    let place = Placement::new(pixels * 3, color, group, start, size, before, after).unwrap();
    let packets = (0..place.universes)
        .map(|number| template(number as u16, size, true))
        .collect();
    (place, packets)
}

#[test]
fn short_spans_go_where_the_others_go() {
    for group in [0, 1, 3, 7, 8, 9, 10, 11, 16, 64, 170] {
        for start in [0, 8, 511] {
            let (place, mut expected) = grouped(1013, start, 511, group);
            let mut actual = expected.clone();
            let input: Vec<u8> = (0..1013 * 4).map(|i| (i * 71) as u8).collect();
            scatter(&mut expected, LEVELS, &place.spans, &input, |to, from| {
                to.copy_from_slice(from)
            });
            scatter(&mut actual, LEVELS, &place.spans, &input, short_copy);
            assert_eq!(actual, expected);
        }
    }
}

#[test]
#[ignore = "paired bounded short-span candidate and retained reference"]
fn benchmark_short_spans() {
    for pixels in [170, 50000] {
        for group in [0, 1, 3, 7, 8, 9, 10, 11, 16, 64, 170] {
            let (place, mut packets) = grouped(pixels, 8, 512, group);
            let input = vec![17; pixels * 4];
            let loops = if pixels == 170 { 10000 } else { 500 };
            for trial in 0..7 {
                for candidate in if trial % 2 == 0 {
                    [false, true]
                } else {
                    [true, false]
                } {
                    let began = Instant::now();
                    for _ in 0..loops {
                        let input = black_box(&input);
                        if candidate {
                            scatter(&mut packets, LEVELS, &place.spans, input, short_copy);
                        } else {
                            scatter(&mut packets, LEVELS, &place.spans, input, |to, from| {
                                to.copy_from_slice(from)
                            });
                        }
                        black_box(&packets);
                    }
                    println!(
                        "short-span pixels={pixels} group={group} trial={trial} candidate={candidate} ns={}",
                        began.elapsed().as_nanos() / loops
                    );
                }
            }
        }
    }
}
