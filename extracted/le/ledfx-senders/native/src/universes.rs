//! The universes of one sender, and the parts that fill their channels.
//!
//! A part is what one light takes: some channels in one or more universes. It writes
//! only between its own first and last channel, so several can share a universe.
use crate::buffer::Span;
use crate::color::Color;
use std::net::SocketAddrV4;

/// Where a frame goes: groups of LEDs one after the other, each between the channels
/// before and after it.
pub struct Placement {
    pub universes: usize,
    /// Runs of the frame's bytes: universe from the first, first byte, channel, count.
    pub spans: Vec<Span>,
    /// The channels before and after the LEDs: universe, channel, value.
    fixed: Vec<(usize, usize, u8)>,
    /// All that belongs to the part: universe, channel, count.
    ranges: Vec<(usize, usize, usize)>,
    short: bool,
}
impl Placement {
    /// `count` channels of red, green and blue, `leds_each` LEDs in a group, or all of
    /// them with 0. An incomplete last group is left out.
    #[allow(clippy::too_many_arguments)]
    pub fn new(
        count: usize,
        color: Color,
        leds_each: usize,
        first_channel: usize,
        universe_size: usize,
        before: &[u8],
        after: &[u8],
    ) -> Result<Self, &'static str> {
        if count == 0 || !(1..=512).contains(&universe_size) {
            return Err("invalid channel count or universe size");
        }
        let (groups, channels) = if leds_each == 0 || leds_each > count / 3 {
            (1, color.sent_count(count)?)
        } else if count.is_multiple_of(3) {
            (count / 3 / leds_each, leds_each * color.channels())
        } else {
            return Err("groups of LEDs need three channels for each LED");
        };
        let end = before
            .len()
            .checked_add(channels)
            .and_then(|n| n.checked_add(after.len()))
            .and_then(|n| n.checked_mul(groups))
            .and_then(|n| n.checked_add(first_channel))
            .ok_or("channel layout overflow")?;
        let mut spans = Vec::new();
        let mut fixed = Vec::new();
        let mut channel = first_channel;
        let mut fix = |channel: &mut usize, values: &[u8]| {
            for &value in values {
                fixed.push((*channel / universe_size, *channel % universe_size, value));
                *channel += 1;
            }
        };
        for group in 0..groups {
            fix(&mut channel, before);
            let mut input = group * channels;
            let group_end = input + channels;
            while input < group_end {
                let n = (universe_size - channel % universe_size).min(group_end - input);
                spans.push((channel / universe_size, input, channel % universe_size, n));
                input += n;
                channel += n;
            }
            fix(&mut channel, after);
        }
        let mut ranges = Vec::new();
        let mut channel = first_channel;
        while channel < end {
            let n = (universe_size - channel % universe_size).min(end - channel);
            ranges.push((channel / universe_size, channel % universe_size, n));
            channel += n;
        }
        Ok(Self {
            universes: end.div_ceil(universe_size),
            spans,
            fixed,
            ranges,
            short: SHORT_COPY_PAYS && channels <= 32,
        })
    }
}

pub struct Universe {
    pub number: u16,
    pub destination: SocketAddrV4,
    /// Whether one of its parts wants an even number of channels in a packet.
    pub even: bool,
    /// The number of its next or last packet, as the protocol counts them.
    pub sequence: u8,
    /// Whether a packet went out. When the last part goes, it stays so until the
    /// receiver has been told.
    pub used: bool,
    /// The parts that reach it, those of them that have had a frame, and those that
    /// were in a picture that went out whole.
    parts: usize,
    filled: usize,
    shown: usize,
}
impl Universe {
    /// Whether it has something to show. Nothing goes out for a part before its first
    /// frame: its channels before and after the LEDs could light it.
    pub fn live(&self) -> bool {
        self.filled > 0
    }
    pub fn taken(&self) -> bool {
        self.parts > 0
    }
    /// Whether its last part is gone, but the receiver doesn't know it yet.
    pub fn left(&self) -> bool {
        self.used && !self.live()
    }
    /// Whether the last picture has all that it shows. Not so after the first frame of
    /// a part, until that went out whole: the last picture has black in its place.
    pub fn whole(&self) -> bool {
        self.shown == self.filled
    }
}

/// The two sets of packets: the next picture, and the last one that went out whole.
#[derive(Clone, Copy, PartialEq)]
pub enum Bank {
    Staging,
    Committed,
}

struct Part {
    first: u16,
    placement: Placement,
    filled: bool,
    /// Whether it was in a picture that went out whole.
    shown: bool,
    /// Whether staging has its last frame.
    fresh: bool,
    /// Which of the banks have the channels before and after the LEDs.
    fixed_in: [bool; 2],
}

pub struct Universes {
    /// Where the channels begin in a packet.
    header: usize,
    /// In the order of their numbers. They stay when their last part goes: a part that
    /// comes back goes on with their sequence numbers.
    all: Vec<Universe>,
    banks: [Vec<Vec<u8>>; 2],
    staging: usize,
    /// A part's index is its name for good, so a removed one leaves a gap.
    parts: Vec<Option<Part>>,
}
impl Universes {
    pub fn new(header: usize) -> Self {
        Self {
            header,
            all: Vec::new(),
            banks: [Vec::new(), Vec::new()],
            staging: 0,
            parts: Vec::new(),
        }
    }

    /// Add a part, with a packet without levels for each of its universes, and where
    /// each goes. A universe that has parts already keeps its packet, or gets the longer
    /// one with what the others show. The caller has checked that no other part has these
    /// channels.
    pub fn add(
        &mut self,
        first: u16,
        placement: Placement,
        templates: Vec<Vec<u8>>,
        destinations: &[SocketAddrV4],
    ) -> Result<usize, &'static str> {
        let count = placement.universes;
        if templates.len() != count
            || destinations.len() != count
            || usize::from(first) + count > usize::from(u16::MAX) + 1
        {
            return Err("invalid universe templates");
        }
        for &(universe, channel, n) in &placement.ranges {
            if self.header + channel + n > templates[universe].len() {
                return Err("a universe is too small for its channels");
            }
        }
        for (i, (template, &destination)) in templates.into_iter().zip(destinations).enumerate() {
            let number = first + i as u16;
            match self.find(number) {
                Ok(at) => {
                    if !self.all[at].taken() {
                        self.all[at].destination = destination;
                        self.all[at].even = false;
                        self.banks[0][at].clone_from(&template);
                        self.banks[1][at] = template;
                    } else if template.len() > self.banks[0][at].len() {
                        for bank in &mut self.banks {
                            let packet = &mut bank[at];
                            packet.resize(template.len(), 0);
                            packet[..self.header].copy_from_slice(&template[..self.header]);
                        }
                    }
                    self.all[at].parts += 1;
                }
                Err(at) => {
                    self.all.insert(
                        at,
                        Universe {
                            number,
                            destination,
                            even: false,
                            sequence: 0,
                            used: false,
                            parts: 1,
                            filled: 0,
                            shown: 0,
                        },
                    );
                    self.banks[0].insert(at, template.clone());
                    self.banks[1].insert(at, template);
                }
            }
        }
        self.parts.push(Some(Part {
            first,
            placement,
            filled: false,
            shown: false,
            fresh: false,
            fixed_in: [false; 2],
        }));
        Ok(self.parts.len() - 1)
    }

    /// How many bytes the packets of a universe have, and whether they have to be even.
    /// Nothing if no part is in it.
    pub fn packet_size(&self, number: u16) -> Option<(usize, bool)> {
        let at = self.find(number).ok()?;
        let universe = &self.all[at];
        universe
            .taken()
            .then(|| (self.banks[0][at].len(), universe.even))
    }

    fn find(&self, number: u16) -> Result<usize, usize> {
        self.all.binary_search_by_key(&number, |u| u.number)
    }

    /// Write a part's bytes into the next picture. False if the part is gone.
    pub fn fill(&mut self, part: usize, bytes: &[u8]) -> bool {
        let Some(Some(part)) = self.parts.get_mut(part) else {
            return false;
        };
        let Ok(first) = self.all.binary_search_by_key(&part.first, |u| u.number) else {
            return false;
        };
        let universes = first..first + part.placement.universes;
        let packets = &mut self.banks[self.staging][universes.clone()];
        if part.placement.short {
            scatter(
                packets,
                self.header,
                &part.placement.spans,
                bytes,
                short_copy,
            );
        } else {
            scatter(
                packets,
                self.header,
                &part.placement.spans,
                bytes,
                |to, from| to.copy_from_slice(from),
            );
        }
        if !part.fixed_in[self.staging] {
            for &(universe, channel, value) in &part.placement.fixed {
                packets[universe][self.header + channel] = value;
            }
            part.fixed_in[self.staging] = true;
        }
        if !part.filled {
            part.filled = true;
            for universe in &mut self.all[universes] {
                universe.filled += 1;
            }
        }
        part.fresh = true;
        true
    }

    /// Complete the next picture: a part without a new frame shows its last one.
    pub fn stage(&mut self) {
        let [first, second] = &mut self.banks;
        let (staging, committed) = if self.staging == 0 {
            (first, second)
        } else {
            (second, first)
        };
        for part in self.parts.iter_mut().flatten() {
            if part.fresh || !part.filled {
                continue;
            }
            let Ok(first) = self.all.binary_search_by_key(&part.first, |u| u.number) else {
                continue;
            };
            for &(universe, channel, n) in &part.placement.ranges {
                let range = self.header + channel..self.header + channel + n;
                staging[first + universe][range.clone()]
                    .copy_from_slice(&committed[first + universe][range]);
            }
            part.fresh = true;
            part.fixed_in[self.staging] = true;
        }
    }

    /// The next picture went out: it is the last one now.
    pub fn commit(&mut self) {
        self.staging ^= 1;
        for part in self.parts.iter_mut().flatten() {
            part.fresh = false;
            if part.shown || !part.filled {
                continue;
            }
            let Ok(first) = self.all.binary_search_by_key(&part.first, |u| u.number) else {
                continue;
            };
            part.shown = true;
            for universe in &mut self.all[first..first + part.placement.universes] {
                universe.shown += 1;
            }
        }
    }

    /// Take a part out and clear its channels, also in the last picture. Gives the
    /// numbers of its universes, if it had a frame.
    pub fn remove(&mut self, part: usize) -> Option<std::ops::Range<usize>> {
        let part = self.parts.get_mut(part)?.take()?;
        let first = self.find(part.first).ok()?;
        for &(universe, channel, n) in &part.placement.ranges {
            for bank in &mut self.banks {
                bank[first + universe][self.header + channel..self.header + channel + n].fill(0);
            }
        }
        for universe in &mut self.all[first..first + part.placement.universes] {
            universe.parts -= 1;
            universe.filled -= usize::from(part.filled);
            universe.shown -= usize::from(part.shown);
        }
        let first = usize::from(part.first);
        part.filled
            .then_some(first..first + part.placement.universes)
    }

    /// Clear every channel of the last picture and the next.
    pub fn clear(&mut self) {
        for packet in self.banks.iter_mut().flatten() {
            packet[self.header..].fill(0);
        }
    }

    pub fn all(&mut self) -> &mut [Universe] {
        &mut self.all
    }

    /// The universes, and the packet of each.
    pub fn packets(&mut self, bank: Bank) -> (&mut [Universe], &mut [Vec<u8>]) {
        let bank = match bank {
            Bank::Staging => self.staging,
            Bank::Committed => self.staging ^ 1,
        };
        (&mut self.all, &mut self.banks[bank])
    }
}

const SHORT_COPY_PAYS: bool = cfg!(all(
    target_arch = "x86_64",
    any(
        target_os = "linux",
        target_os = "windows",
        target_os = "macos"
    )
));

#[inline]
pub fn scatter(
    packets: &mut [Vec<u8>],
    header: usize,
    spans: &[Span],
    bytes: &[u8],
    copy: impl Fn(&mut [u8], &[u8]),
) {
    for &(universe, input, channel, n) in spans {
        let channel = header + channel;
        copy(
            &mut packets[universe][channel..channel + n],
            &bytes[input..input + n],
        );
    }
}

#[inline]
pub fn short_copy(output: &mut [u8], input: &[u8]) {
    let n = output.len();
    assert_eq!(n, input.len());
    match n {
        0 => {}
        1 => output[0] = input[0],
        2 => output.copy_from_slice(input),
        3 => {
            output[..2].copy_from_slice(&input[..2]);
            output[2] = input[2];
        }
        4..=7 => {
            output[..4].copy_from_slice(&input[..4]);
            output[n - 4..].copy_from_slice(&input[n - 4..]);
        }
        8..=15 => {
            output[..8].copy_from_slice(&input[..8]);
            output[n - 8..].copy_from_slice(&input[n - 8..]);
        }
        16..=32 => {
            output[..16].copy_from_slice(&input[..16]);
            output[n - 16..].copy_from_slice(&input[n - 16..]);
        }
        _ => output.copy_from_slice(input),
    }
}

#[cfg(test)]
#[path = "../tests/universes.rs"]
mod tests;
