use super::*;

const HEADER: usize = 2;
fn address() -> SocketAddrV4 {
    "192.0.2.10:6454".parse().unwrap()
}
fn add(
    all: &mut Universes,
    first: u16,
    size: usize,
    place: Placement,
) -> Result<usize, &'static str> {
    let count = place.universes;
    all.add(
        first,
        place,
        vec![vec![0; HEADER + size]; count],
        &vec![address(); count],
    )
}
fn send(all: &mut Universes) -> Vec<Vec<u8>> {
    all.stage();
    let sent = all
        .packets(Bank::Staging)
        .1
        .iter()
        .map(|p| p[HEADER..].to_vec())
        .collect();
    all.commit();
    sent
}

#[test]
fn groups_stand_between_their_channels_across_universes() {
    let color = Color::new("RGB", "Zero").unwrap();
    // Five LEDs in groups of two: the last one has no group.
    let place = Placement::new(15, color, 2, 3, 5, &[91, 92], &[93]).unwrap();
    assert_eq!(place.universes, 5);
    let mut all = Universes::new(HEADER);
    let part = add(&mut all, 7, 5, place).unwrap();
    let bytes: Vec<u8> = (1..=20).collect();
    assert!(all.fill(part, &bytes));
    let mut expected = vec![0, 0, 0, 91, 92];
    expected.extend(1..=8);
    expected.extend([93, 91, 92]);
    expected.extend(9..=16);
    expected.push(93);
    assert_eq!(send(&mut all).concat(), expected);
}

#[test]
fn impossible_layouts_are_refused() {
    let place =
        |count, color, each, size| Placement::new(count, color, each, 0, size, &[], &[]).is_err();
    let white = Color::new("RGB", "Zero").unwrap();
    assert!(place(0, Color::RGB, 0, 512));
    assert!(place(3, Color::RGB, 0, 0));
    assert!(place(3, Color::RGB, 0, 513));
    assert!(place(4, white, 0, 512));
    assert!(place(7, Color::RGB, 1, 512));
    assert!(!place(4, Color::RGB, 0, 512));
    let ambles = vec![0; 8];
    let huge = Placement::new(3, Color::RGB, 0, usize::MAX - 4, 512, &ambles, &[]);
    assert!(huge.is_err());
}

/// Parts that come, go, fill their channels or not, in any order: each universe shows
/// what a plain model of the channels says.
#[test]
fn no_part_ever_writes_into_the_channels_of_another() {
    const SIZE: usize = 10;
    const PARTS: [(usize, usize, usize); 4] = [(0, 3, 6), (9, 2, 9), (20, 1, 15), (37, 0, 3)];
    let mut seed = 1u32;
    let mut random = move |below: usize| {
        seed = seed.wrapping_mul(1_103_515_245).wrapping_add(12345);
        (seed >> 16) as usize % below
    };
    let mut all = Universes::new(HEADER);
    let mut parts: [Option<usize>; 4] = [None; 4];
    let mut model = [0u8; 50];
    for _ in 0..5000 {
        let which = random(PARTS.len());
        let (start, before, count) = PARTS[which];
        let channels = start..start + before + count;
        match (random(4), parts[which]) {
            (0, Some(part)) => {
                all.remove(part);
                assert!(!all.fill(part, &vec![1; count]));
                parts[which] = None;
                model[channels].fill(0);
            }
            (1 | 2, Some(part)) => {
                let bytes: Vec<u8> = (0..count).map(|_| random(256) as u8).collect();
                assert!(all.fill(part, &bytes));
                model[start..start + before].fill(200 + which as u8);
                model[start + before..channels.end].copy_from_slice(&bytes);
            }
            (_, None) => {
                let ambles = vec![200 + which as u8; before];
                let first = start / SIZE;
                let place =
                    Placement::new(count, Color::RGB, 0, start % SIZE, SIZE, &ambles, &[]).unwrap();
                parts[which] = Some(add(&mut all, first as u16, SIZE, place).unwrap());
            }
            _ => {}
        }
        if random(3) == 0 {
            let numbers: Vec<_> = all.all().iter().map(|u| usize::from(u.number)).collect();
            assert!(numbers.is_sorted());
            for (number, levels) in numbers.into_iter().zip(send(&mut all)) {
                assert_eq!(levels, model[number * SIZE..(number + 1) * SIZE]);
            }
        }
    }
}

#[test]
fn a_universe_is_live_from_its_first_frame_until_its_last_part_goes() {
    let mut all = Universes::new(HEADER);
    let place = |channel| Placement::new(3, Color::RGB, 0, channel, 10, &[255], &[]).unwrap();
    let first = add(&mut all, 4, 10, place(0)).unwrap();
    let second = add(&mut all, 4, 10, place(5)).unwrap();
    let state = |all: &mut Universes| (all.all()[0].taken(), all.all()[0].live());
    assert_eq!(state(&mut all), (true, false));
    // The channel before the second part's LEDs waits for its first frame.
    all.fill(first, &[1, 2, 3]);
    assert_eq!(send(&mut all), [[255, 1, 2, 3, 0, 0, 0, 0, 0, 0]]);
    assert_eq!(state(&mut all), (true, true));
    assert!(all.all()[0].whole());
    all.fill(second, &[4, 5, 6]);
    assert!(!all.all()[0].whole());
    assert_eq!(all.remove(second), Some(4..5));
    assert!(all.all()[0].whole());
    let second = add(&mut all, 4, 10, place(5)).unwrap();
    assert_eq!(all.remove(first), Some(4..5));
    assert_eq!(state(&mut all), (true, false));
    assert_eq!(all.remove(second), None);
    assert_eq!(state(&mut all), (false, false));
    // Another size, now that nobody is left in it.
    let place = Placement::new(12, Color::RGB, 0, 0, 12, &[], &[]).unwrap();
    assert!(add(&mut all, 4, 12, place).is_ok());
}

#[test]
fn a_packet_grows_for_a_part_that_needs_a_longer_one() {
    let mut all = Universes::new(HEADER);
    let place = |channel, size| Placement::new(3, Color::RGB, 0, channel, size, &[], &[]).unwrap();
    let short = add(&mut all, 4, 6, place(0, 6)).unwrap();
    all.fill(short, &[1, 2, 3]);
    assert_eq!(send(&mut all), [[1, 2, 3, 0, 0, 0]]);
    let long = add(&mut all, 4, 8, place(5, 8)).unwrap();
    assert_eq!(all.packet_size(4), Some((HEADER + 8, false)));
    // The first part has no new frame, and both sets of packets have its last.
    for _ in 0..2 {
        assert_eq!(send(&mut all), [[1, 2, 3, 0, 0, 0, 0, 0]]);
    }
    all.fill(long, &[4, 5, 6]);
    assert_eq!(send(&mut all), [[1, 2, 3, 0, 0, 4, 5, 6]]);
    // It stays long, so that the receiver hears that the last channels are dark.
    all.remove(long);
    assert_eq!(send(&mut all), [[1, 2, 3, 0, 0, 0, 0, 0]]);
    all.remove(short);
    assert_eq!(all.packet_size(4), None);
    add(&mut all, 4, 6, place(0, 6)).unwrap();
    assert_eq!(all.packet_size(4), Some((HEADER + 6, false)));
    // A part doesn't fit into a packet of its own that is too short.
    assert!(add(&mut all, 4, 6, place(4, 8)).is_err());
}

#[test]
fn short_copy_matches_every_length_and_unaligned_offset() {
    for n in 0..=512 {
        for offset in 0..32 {
            let input: Vec<u8> = (0..n + offset).map(|i| (i * 79) as u8).collect();
            let mut actual = vec![0xa5; n + offset + 8];
            let mut expected = actual.clone();
            expected[offset..offset + n].copy_from_slice(&input[offset..]);
            short_copy(&mut actual[offset..offset + n], &input[offset..]);
            assert_eq!(actual, expected, "n={n} offset={offset}");
        }
    }
}
