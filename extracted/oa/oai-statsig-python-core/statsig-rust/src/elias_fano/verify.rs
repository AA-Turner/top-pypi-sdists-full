//! Consecutive one bits are members of the same bucket. Only their
//! lows need comparing, since each zero increases the high part.
use super::{Ef, MAX_SPAN_BITS, RESTART_BUCKETS, invalid, read_u32, read_u64};
use std::io;

const GROUP: usize = 12;

// Bit 0 of the input is the predecessor of the next 12 unary bits.
// Each entry packs a 12-bit mask indexed by member ordinal above a
// 4-bit member count. A set mask bit asks us to compare with the prior low.
static PAIRS: [u16; 2 << GROUP] = {
    let mut table = [0; 2 << GROUP];
    let mut bits = 1;
    while bits < table.len() {
        let suffix = table[bits >> 1];
        table[bits] = if bits & 2 == 0 {
            suffix
        } else {
            let mask = ((suffix >> 4) << 1) | (bits & 1) as u16;
            (mask << 4) | ((suffix & 15) + 1)
        };
        bits += 1;
    }
    table
};

#[inline]
fn adjacent_members<const GROUPS: usize>(bits: u64) -> (u64, usize) {
    let mut pairs = 0;
    let mut count = 0;
    for i in 0..GROUPS {
        let entry = PAIRS[(bits >> (GROUP * i)) as usize & (PAIRS.len() - 1)];
        pairs |= u64::from(entry >> 4) << count;
        count += (entry & 15) as usize;
    }
    (pairs, count)
}

impl Ef {
    /// Visits the 48-bit ranks of a snapshot in increasing order, checking
    /// restart offsets, bucket occupancy and member order along the way.
    ///
    /// Returns `Ok(true)` after visiting every rank. If the visitor returns
    /// false, returns `Ok(false)` without validating the remaining ranks.
    pub fn walk(self, m: &[u8], mut visit: impl FnMut(u64) -> bool) -> io::Result<bool> {
        let mut ordinal = 0;
        for first_bucket in (0..self.buckets()).step_by(RESTART_BUCKETS) {
            let (start, end) = self.restart_span(m, first_bucket);
            if start != first_bucket + ordinal
                || end
                    .checked_sub(start)
                    .is_none_or(|span| span > MAX_SPAN_BITS)
            {
                return Err(invalid("bad EF restart or density"));
            }

            let next_bucket = (first_bucket + RESTART_BUCKETS).min(self.buckets());
            let mut previous = None;
            let mut cursor = start;
            // A bit position minus the preceding members counts zero separators.
            // Walk until the block's last separator, then verify the next restart.
            while cursor < next_bucket + ordinal {
                let mut word = self.word(m, cursor);
                while word != 0 {
                    let bucket = cursor + word.trailing_zeros() as usize - ordinal;
                    if bucket >= next_bucket {
                        break;
                    }
                    if ordinal == self.count {
                        return Err(invalid("bad EF occupancy"));
                    }
                    let rank = ((bucket as u64) << self.low_bits) | self.low(m, ordinal);
                    if previous.is_some_and(|p| p >= rank) {
                        return Err(invalid("bad EF member"));
                    }
                    if !visit(rank) {
                        return Ok(false);
                    }
                    previous = Some(rank);
                    ordinal += 1;
                    word &= word - 1;
                }
                cursor += 64 - cursor % 8;
            }
        }
        if ordinal != self.count {
            return Err(invalid("bad EF count"));
        }
        Ok(true)
    }

    pub(crate) fn validate_blocks(self, image: &[u8]) -> io::Result<()> {
        if read_u32(image, self.directory) != 0 {
            return Err(invalid("bad EF restart or density"));
        }
        // With fewer than 24 members per block on average, six groups
        // usually cover the span. Use seven for denser images.
        if self.count * 4 < self.buckets() * 3 {
            self.validate_spans::<3>(image)
        } else {
            self.validate_spans::<4>(image)
        }
    }

    fn validate_spans<const RIGHT: usize>(self, image: &[u8]) -> io::Result<()> {
        const SPLIT: usize = 3 * GROUP;
        let separators = RESTART_BUCKETS.min(self.buckets());
        let lows = &image[self.lows..self.highs];
        // An unaligned word covers at least 57 bits. Read the leading
        // bits of both lows together, then resolve ties at full width.
        let width = self.low_bits.min(57 - self.low_bits);
        let masks: [u64; 8] = std::array::from_fn(|i| ((1 << width) - 1) << i);

        for first in (0..self.buckets()).step_by(RESTART_BUCKETS) {
            let (start, end) = self.restart_span(image, first);
            if end <= start || end - start > MAX_SPAN_BITS || end > self.count + first + separators
            {
                return Err(invalid("bad EF restart or density"));
            }
            // Each validated block ends in zero and has one separator
            // per bucket, so the preceding ones number start - first.
            let ordinal = start - first;
            let span = end - start;
            if !(SPLIT..=SPLIT + RIGHT * GROUP).contains(&span) {
                self.validate_chunks(image, start, end, ordinal, separators)?;
                continue;
            }

            // Implicit leading separator. Overlap the windows by one
            // bit to catch pairs crossing the split.
            let left = self.word(image, start) << 1;
            let right = self.word(image, start + SPLIT - 1);
            let terminal = 1u64 << (span - SPLIT);
            let (left_pairs, left_count) = adjacent_members::<3>(left);
            let (right_pairs, right_count) = adjacent_members::<RIGHT>(right & (terminal - 1));
            if right & terminal != 0 || left_count + right_count + separators != span {
                return Err(invalid("bad EF occupancy"));
            }

            // At most 84 bits minus 32 separators, or a partial block
            // with fewer than 32 members. Both masks fit in one word.
            let mut pairs = left_pairs | (right_pairs << left_count);
            while pairs != 0 {
                let i = ordinal + pairs.trailing_zeros() as usize;
                let bit = i * self.low_bits - width;
                let word = read_u64(lows, bit / 8);
                let mask = masks[bit % 8];
                let previous = word & mask;
                let current = (word >> self.low_bits) & mask;
                if previous >= current
                    && (previous != current
                        || width == self.low_bits
                        || self.low(image, i - 1) >= self.low(image, i))
                {
                    return Err(invalid("bad EF member"));
                }
                pairs &= pairs - 1;
            }
        }
        // The final restart span ends at buckets + count.
        Ok(())
    }

    // Short and dense spans use bounded chunks with a predecessor bit.
    #[inline(never)]
    fn validate_chunks(
        self,
        image: &[u8],
        start: usize,
        end: usize,
        mut ordinal: usize,
        separators: usize,
    ) -> io::Result<()> {
        let mut carry = 0;
        let mut zeros = 0;
        for pos in (start..end).step_by(4 * GROUP) {
            let len = (end - pos).min(4 * GROUP);
            let bits = self.word(image, pos) & ((1 << len) - 1);
            let (mut pairs, count) = adjacent_members::<4>((bits << 1) | carry);
            if ordinal + count > self.count {
                return Err(invalid("bad EF occupancy"));
            }
            while pairs != 0 {
                let i = ordinal + pairs.trailing_zeros() as usize;
                if self.low(image, i - 1) >= self.low(image, i) {
                    return Err(invalid("bad EF member"));
                }
                pairs &= pairs - 1;
            }
            carry = bits >> (len - 1);
            ordinal += count;
            zeros += len - count;
        }
        if carry != 0 || zeros != separators {
            return Err(invalid("bad EF occupancy"));
        }
        Ok(())
    }
}
