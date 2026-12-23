//! The compact section stores the member count, a restart directory, packed low
//! bits in sorted order, and a unary high-bit stream. Each high bucket contributes
//! one set bit per member followed by a zero separator. Directory entries are
//! bit offsets into that stream, or direct bucket boundaries for dense resident blocks.
//! Both bit arrays have eight bytes of read padding.
use super::{checked_add, checked_mul, invalid, read_u32, read_u64};
use crate::hashing::IdListFingerprintWidth as Width;
use std::{cmp::Ordering, io};

#[path = "keys.rs"]
mod keys;
#[path = "verify.rs"]
mod verify;

const RESTART_BUCKETS: usize = 32;
// Includes each bucket's zero separator. Starting at its restart, lookup
// reads at most about ten high-bit words (including an unaligned start and
// a repeated word at the target bucket). This bounds scanning, not latency.
const MAX_SPAN_BITS: usize = 512;
// Each full block reserves one separator per bucket. The bucket count is
// a power of two and at least the member count, so a partial block can
// occur only in a list too small to reach this limit.
const MAX_BLOCK_MEMBERS: usize = MAX_SPAN_BITS - RESTART_BUCKETS;
pub(super) const RANK_BITS: usize = Width::Bits48 as usize;
pub(crate) const MAX_KEY_BYTES: usize = Width::Bits144.bytes();
pub(crate) type KeyBytes = [u8; MAX_KEY_BYTES];
pub(crate) const PREFIX_BYTES: usize = RANK_BITS / 8;
const MAX_COUNT: usize = u32::MAX as usize / 3;
// Values beyond any possible bit offset index direct bucket boundaries.
const MAX_BUCKETS: usize = MAX_COUNT.next_power_of_two();
const DIRECT: u32 = (MAX_COUNT + MAX_BUCKETS) as u32;
const _: () = assert!((u32::MAX - DIRECT) as usize >= MAX_BUCKETS / RESTART_BUCKETS);
const U: u64 = 1 << RANK_BITS;

/// Sorts by the 48-bit rank, with the operation in the spare low bit.
#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub struct RankEdit(u64);

impl RankEdit {
    pub fn new(rank: u64, present: bool) -> Self {
        debug_assert!(rank < U);
        Self((rank << 1) | u64::from(present))
    }

    pub fn rank(self) -> u64 {
        self.0 >> 1
    }

    pub fn present(self) -> bool {
        self.0 & 1 != 0
    }
}

#[derive(Clone, Copy)]
pub struct Ef {
    pub count: usize,
    low_bits: usize,
    tail_bytes: u8,
    // Decided while building the image. Rank lookups need neither a key suffix
    // nor special handling for direct offsets in dense blocks.
    has_extensions: bool,
    directory: usize,
    lows: usize,
    highs: usize,
    pub end: usize,
}

// Return the bit position of the nth set bit (1 <= n <= 64), or the number
// of set bits if the search must continue in the next word.
#[inline]
fn select(bits: u64, n: usize) -> Result<usize, usize> {
    const BYTE_ONES: u64 = 0x0101_0101_0101_0101;
    const BYTE_HIGH: u64 = 0x8080_8080_8080_8080;
    // Parallel population counts in pairs, nibbles and finally bytes.
    let pairs = bits - ((bits >> 1) & 0x5555_5555_5555_5555);
    let nibbles = (pairs & 0x3333_3333_3333_3333) + ((pairs >> 2) & 0x3333_3333_3333_3333);
    let bytes = (nibbles + (nibbles >> 4)) & 0x0f0f_0f0f_0f0f_0f0f;
    let prefix = bytes.wrapping_mul(BYTE_ONES);
    // Counts are at most 64. Setting each high bit prevents borrowing
    // between bytes and leaves it set exactly where the count reaches n.
    let reached = ((prefix | BYTE_HIGH) - n as u64 * BYTE_ONES) & BYTE_HIGH;
    if reached == 0 {
        return Err((prefix >> 56) as usize);
    }
    let shift = reached.trailing_zeros() & !7;
    let before = ((prefix << 8) >> shift) as u8 as usize;
    let byte = (bits >> shift) as u8;
    // Store the positions of the set bits in a byte, one nibble per position.
    static POSITIONS: [u32; 256] = {
        let mut table = [0; 256];
        let mut i = 1usize;
        while i < table.len() {
            table[i] = i.trailing_zeros() | (table[i & (i - 1)] << 4);
            i += 1;
        }
        table
    };
    let position = (POSITIONS[byte as usize] >> (4 * (n - before - 1))) & 7;
    Ok((shift + position) as usize)
}

impl Ef {
    pub(crate) fn section_layout(prefix: &[u8], total: u64) -> io::Result<Ef> {
        if prefix.len() < super::COUNT_BYTES {
            return Err(invalid("invalid EF section length"));
        }
        let count =
            usize::try_from(read_u64(prefix, 0)).map_err(|_| invalid("invalid EF count"))?;
        let ef = Ef::layout(count, super::COUNT_BYTES)?;
        if ef.end as u64 != total {
            return Err(invalid("EF section length mismatch"));
        }
        Ok(ef)
    }

    fn is_snapshot_layout(self) -> bool {
        self.uses_rank_lookup() && self.count > 0 && self.end == self.tail_start()
    }

    /// Borrow the encoded section, including the count immediately before the restart directory.
    pub fn encoded_section(self, image: &[u8]) -> Option<&[u8]> {
        if !self.is_snapshot_layout() {
            return None;
        }
        let start = self.directory.checked_sub(super::COUNT_BYTES)?;
        image.get(start..self.end)
    }

    pub fn supports_count(count: usize) -> bool {
        (1..=MAX_COUNT).contains(&count)
    }

    pub fn layout(count: usize, start: usize) -> io::Result<Self> {
        if !Self::supports_count(count) {
            return Err(invalid("unsupported EF count"));
        }
        Self::layout_for_width(Width::Bits48, count, start)
    }

    fn layout_for_width(width: Width, count: usize, start: usize) -> io::Result<Self> {
        let low_bits = (U / count.max(1) as u64).ilog2() as usize;
        let buckets = (U >> low_bits) as usize;
        let directory = start;
        let lows = checked_add(
            directory,
            checked_mul(buckets.div_ceil(RESTART_BUCKETS), 4)?,
        )?;
        // Padding permits a single unaligned little-endian word read at the end.
        let highs = checked_add(
            lows,
            checked_add(checked_mul(count, low_bits)?.div_ceil(8), 8)?,
        )?;
        let end = checked_add(
            highs,
            checked_add(checked_add(buckets, count)?.div_ceil(8), 8)?,
        )?;
        let tail_bytes = width.bytes() - PREFIX_BYTES;
        Ok(Self {
            count,
            low_bits,
            tail_bytes: tail_bytes as u8,
            has_extensions: tail_bytes != 0,
            directory,
            lows,
            highs,
            end: checked_add(end, checked_mul(count, tail_bytes)?)?,
        })
    }

    pub(crate) fn key_bytes(&self) -> usize {
        PREFIX_BYTES + self.tail_bytes()
    }

    pub(crate) fn tail_bytes(&self) -> usize {
        self.tail_bytes as usize
    }

    pub(crate) fn uses_rank_lookup(&self) -> bool {
        !self.has_extensions
    }

    fn buckets(self) -> usize {
        (U >> self.low_bits) as usize
    }

    fn tail_start(self) -> usize {
        self.highs + (self.buckets() + self.count).div_ceil(8) + 8
    }

    /// Ranks are native-endian words so a download buffer need not be aligned for u64.
    pub fn for_sorted_ranks(numbers: &[[u8; 8]]) -> io::Result<Option<Self>> {
        if !Self::supports_count(numbers.len()) {
            return Ok(None);
        }
        let ef = Self::layout(numbers.len(), 8)?;
        let block =
            |i: usize| (u64::from_ne_bytes(numbers[i]) >> ef.low_bits) / RESTART_BUCKETS as u64;
        // A block overflows if it contains both ends of this window.
        let mut first = 0;
        while first + MAX_BLOCK_MEMBERS < numbers.len() {
            let last = block(first + MAX_BLOCK_MEMBERS);
            if block(first) == last {
                return Ok(None);
            }
            // Only the last block can continue past the window.
            first += MAX_BLOCK_MEMBERS;
            while block(first - 1) == last {
                first -= 1;
            }
        }
        Ok(Some(ef))
    }

    /// An unchanged bucket width lets us check density before walking the base.
    /// Each sorted edit must add an absent rank or remove a present rank.
    pub fn density_rejects_edits(self, base: &[u8], next: Self, edits: &[RankEdit]) -> bool {
        if self.low_bits != next.low_bits || !self.is_snapshot_layout() {
            return false; // The streaming packer checks density in the new layout.
        }
        let block = |edit: RankEdit| (edit.rank() >> self.low_bits) as usize / RESTART_BUCKETS;
        edits
            .chunk_by(|a, b| block(*a) == block(*b))
            .any(|changes| {
                let bucket = block(changes[0]) * RESTART_BUCKETS;
                let (start, end) = self.restart_span(base, bucket);
                // The old span includes this block's zero separators. A normalized
                // addition contributes one high bit; a removal takes one away.
                let additions = changes.iter().filter(|edit| edit.present()).count() as i64;
                end as i64 - start as i64 + 2 * additions - changes.len() as i64
                    > MAX_SPAN_BITS as i64
            })
    }

    fn restart_span(self, bytes: &[u8], bucket: usize) -> (usize, usize) {
        let offset = self.directory + 4 * (bucket / RESTART_BUCKETS);
        let start = read_u32(bytes, offset) as usize;
        let end = if bucket + RESTART_BUCKETS < self.buckets() {
            read_u32(bytes, offset + 4) as usize
        } else {
            self.buckets() + self.count
        };
        (start, end)
    }

    fn write_restart(self, bytes: &mut [u8], bucket: usize, ordinal: usize) {
        let offset = self.directory + 4 * (bucket / RESTART_BUCKETS);
        bytes[offset..offset + 4].copy_from_slice(&((bucket + ordinal) as u32).to_le_bytes());
    }

    fn write_rank(self, bytes: &mut [u8], bucket: usize, ordinal: usize, rank: u64) {
        let high = bucket + ordinal;
        bytes[self.highs + high / 8] |= 1 << (high % 8);
        let bit = ordinal * self.low_bits;
        let offset = self.lows + bit / 8;
        let low = rank & ((1u64 << self.low_bits) - 1);
        let word = read_u64(bytes, offset) | (low << (bit % 8));
        bytes[offset..offset + 8].copy_from_slice(&word.to_le_bytes());
    }

    /// Pack sorted, density-checked ranks directly into a zeroed EF section.
    /// The first eight bytes of the output hold the little-endian count.
    pub fn pack(self, numbers: &[[u8; 8]], bytes: &mut [u8]) {
        bytes[..8].copy_from_slice(&(self.count as u64).to_le_bytes());
        let (header, streams) = bytes.split_at_mut(self.lows);
        let (lows, highs) = streams.split_at_mut(self.highs - self.lows);
        let mut restart = 0;
        let mask = (1 << self.low_bits) - 1;
        let mut carry = 0;
        for (ordinal, number) in numbers.iter().enumerate() {
            let rank = u64::from_ne_bytes(*number);
            let bucket = (rank >> self.low_bits) as usize;
            while restart <= bucket {
                self.write_restart(header, restart, ordinal);
                restart += RESTART_BUCKETS;
            }
            let high = bucket + ordinal;
            highs[high / 8] |= 1 << (high % 8);
            let bit = ordinal * self.low_bits;
            let offset = bit / 8;
            // Overwrite complete bytes, carrying only the last partial
            // byte into the next store. Read padding covers the final word.
            let low = (rank & mask) << (bit % 8);
            let word = carry | low;
            lows[offset..offset + 8].copy_from_slice(&word.to_le_bytes());
            let full_bytes = (bit % 8 + self.low_bits) / 8;
            carry = low >> (8 * full_bytes);
        }
        while restart < self.buckets() {
            self.write_restart(header, restart, numbers.len());
            restart += RESTART_BUCKETS;
        }
    }

    /// Start an image whose final count is known. The EF section must be zeroed.
    /// As with bulk packing, the count is written at the start of the buffer.
    pub fn stream(self, bytes: &mut [u8]) -> StreamPacker<'_> {
        bytes[..8].copy_from_slice(&(self.count as u64).to_le_bytes());
        StreamPacker {
            layout: self,
            bytes,
            ordinal: 0,
            next_restart: 0,
            block_start: 0,
            last_rank: 0,
        }
    }
    fn word(&self, m: &[u8], b: usize) -> u64 {
        read_u64(m, self.highs + b / 8) >> (b % 8)
    }
    fn low(&self, m: &[u8], i: usize) -> u64 {
        let b = i * self.low_bits;
        (read_u64(m, self.lows + b / 8) >> (b % 8)) & ((1u64 << self.low_bits) - 1)
    }
    #[inline]
    fn seek_bucket(&self, m: &[u8], mut bit: usize, k: usize) -> (usize, u64) {
        let mut skip = k % RESTART_BUCKETS;
        let separators = loop {
            // Insert a separator before this word so selecting the previous
            // separator gives the bucket start even when skip is zero.
            let separators = !read_u64(m, self.highs + bit / 8) >> (bit % 8);
            match select((separators << 1) | 1, skip + 1) {
                Ok(offset) => {
                    bit += offset;
                    break separators >> offset;
                }
                Err(count) => {
                    // Exclude the inserted separator and revisit the last
                    // bit if it was shifted out of a full word.
                    skip -= count - 1;
                    bit += (64 - bit % 8).min(63);
                }
            }
        };
        (bit, separators)
    }

    #[inline]
    pub fn contains(self, m: &[u8], x: u64) -> bool {
        if x >= U {
            return false;
        }
        if self.uses_rank_lookup() {
            self.contains_snapshot_rank(m, x)
        } else {
            self.tail_bytes == 0 && self.lookup::<true>(m, x, |_| Ordering::Equal)
        }
    }

    #[inline]
    pub(crate) fn contains_snapshot_rank(&self, m: &[u8], x: u64) -> bool {
        debug_assert!(self.uses_rank_lookup() && x < U);
        self.lookup::<false>(m, x, |_| Ordering::Equal)
    }

    #[inline]
    fn lookup<const CHECK_DIRECT: bool>(
        &self,
        m: &[u8],
        x: u64,
        compare_tail: impl Fn(usize) -> Ordering,
    ) -> bool {
        debug_assert!(CHECK_DIRECT || !self.has_extensions);
        let k = (x >> self.low_bits) as usize;
        let mask = (1u64 << self.low_bits) - 1;
        let needle = x & mask;
        let entry = read_u32(m, self.directory + 4 * (k / RESTART_BUCKETS));
        if CHECK_DIRECT && entry >= DIRECT {
            let (start, end) = self.direct_bounds(m, (entry - DIRECT) as usize, k);
            return self.search_lows(m, start, end - start, needle, compare_tail);
        }
        let (bit, separators) = self.seek_bucket(m, entry as usize, k);
        let start = bit - k;
        // A separator in the first three bits means at most two members.
        if separators & 0b111 != 0 {
            // Compare both lows and ignore any beyond the separator. Even
            // at an empty final bucket these reads extend at most 6 + 8
            // bytes beyond the lows, covered by the two streams' padding.
            let first = start * self.low_bits;
            let pos = self.lows + first / 8;
            let shift = first % 8;
            let pair = read_u64(m, pos) >> shift;
            let second = if self.low_bits <= 28 {
                // Two lows and up to seven leading bits fit in one word.
                pair >> self.low_bits
            } else {
                read_u64(m, pos + self.low_bits / 8) >> (shift + self.low_bits % 8)
            };
            let first_matches = (separators & 1 == 0) & (pair & mask == needle);
            let second_matches = (separators & 3 == 0) & (second & mask == needle);
            return (first_matches && compare_tail(start).is_eq())
                | (second_matches && compare_tail(start + 1).is_eq());
        }
        let n = self.bucket_len(m, bit, separators);
        self.search_lows(m, start, n, needle, compare_tail)
    }

    #[inline]
    fn bucket_len(&self, m: &[u8], bit: usize, separators: u64) -> usize {
        let mut n = separators.trailing_zeros() as usize;
        if separators == 0 {
            // The bucket's separator is beyond the word used to find its start.
            let mut end = bit;
            loop {
                let available = 64 - end % 8;
                let run = self.word(m, end).trailing_ones() as usize;
                end += run;
                if run < available {
                    break;
                }
            }
            n = end - bit;
        }
        n
    }

    #[inline(never)]
    fn search_lows(
        &self,
        m: &[u8],
        start: usize,
        n: usize,
        needle: u64,
        compare_tail: impl Fn(usize) -> Ordering,
    ) -> bool {
        let compare = |i| self.low(m, i).cmp(&needle).then_with(|| compare_tail(i));
        if n < 8 {
            return (start..start + n).any(|i| compare(i).is_eq());
        }
        let mut a = start;
        let mut b = start + n;
        while a < b {
            let mid = a + (b - a) / 2;
            if compare(mid).is_lt() {
                a = mid + 1
            } else {
                b = mid
            }
        }
        a < start + n && compare(a).is_eq()
    }
}

pub struct StreamPacker<'a> {
    layout: Ef,
    bytes: &'a mut [u8],
    ordinal: usize,
    next_restart: usize,
    block_start: usize,
    last_rank: u64,
}

impl StreamPacker<'_> {
    // Empty blocks still need directory entries. They all begin at the same
    // member ordinal but have different offsets in the unary stream.
    fn write_restarts_before(&mut self, limit: usize) {
        while self.next_restart < limit {
            self.layout
                .write_restart(self.bytes, self.next_restart, self.ordinal);
            self.next_restart += RESTART_BUCKETS;
            self.block_start = self.ordinal;
        }
    }

    /// Returns false if this rank cannot be appended to the candidate image.
    pub fn push(&mut self, rank: u64) -> bool {
        if self.ordinal == self.layout.count
            || rank >= U
            || (self.ordinal > 0 && rank <= self.last_rank)
        {
            return false;
        }
        self.write_prefix(rank, false)
    }

    fn write_prefix(&mut self, rank: u64, allow_dense: bool) -> bool {
        let bucket = (rank >> self.layout.low_bits) as usize;
        self.write_restarts_before(bucket + 1);
        if !allow_dense && self.ordinal - self.block_start >= MAX_BLOCK_MEMBERS {
            return false;
        }
        self.layout
            .write_rank(self.bytes, bucket, self.ordinal, rank);
        self.last_rank = rank;
        self.ordinal += 1;
        true
    }

    pub fn finish(mut self) -> bool {
        if self.ordinal != self.layout.count {
            return false;
        }
        self.write_restarts_before(self.layout.buckets());
        true
    }
}

/// Validated layout and the immutable section it indexes.
pub(crate) struct EfView<'a> {
    image: &'a [u8],
    pub(crate) layout: Ef,
}

impl<'a> EfView<'a> {
    pub(crate) fn validate(image: &'a [u8]) -> io::Result<Self> {
        let layout = Ef::section_layout(image, image.len() as u64)?;
        layout.validate_blocks(image)?;
        Ok(Self { image, layout })
    }

    pub(crate) fn contains(&self, rank: u64) -> bool {
        rank < U && self.layout.contains_snapshot_rank(self.image, rank)
    }

    pub(crate) fn ranks(&self) -> impl Iterator<Item = u64> + '_ {
        self.layout.ranks(self.image)
    }
}

impl Ef {
    pub(crate) fn ranks(self, image: &[u8]) -> impl Iterator<Item = u64> + '_ {
        let mut next_word = 0;
        let mut members = 0;
        let mut ordinals = 0..self.count;
        std::iter::from_fn(move || {
            let ordinal = ordinals.next()?;
            while members == 0 {
                members = self.word(image, next_word);
                next_word += 64;
            }
            let high = next_word - 64 + members.trailing_zeros() as usize - ordinal;
            members &= members - 1;
            Some(((high as u64) << self.low_bits) | self.low(image, ordinal))
        })
    }
}

#[cfg(test)]
#[path = "tests.rs"]
mod tests;
