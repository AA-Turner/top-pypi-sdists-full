//! The low part of a key can extend past its packed 48-bit prefix. These
//! trailing bytes follow the unary stream in ordinal order. A block whose
//! unary span exceeds the scan limit gets 33 direct boundaries after the
//! last tail. All offsets in Ef refer to its caller's byte slice.
use super::{
    DIRECT, Ef, KeyBytes, MAX_SPAN_BITS, PREFIX_BYTES, RESTART_BUCKETS, Width, checked_mul,
    invalid, read_u32,
};
use crate::elias_fano::COUNT_BYTES;
use std::io;

const BOUNDS_BYTES: usize = (RESTART_BUCKETS + 1) * 4;

fn prefix(key: &[u8]) -> u64 {
    let mut rank = [0; 8];
    rank[8 - PREFIX_BYTES..].copy_from_slice(&key[..PREFIX_BYTES]);
    u64::from_be_bytes(rank)
}

impl Ef {
    /// Pack distinct sorted big-endian keys.
    /// Only the first `width.bytes()` bytes of each input key are significant.
    pub(crate) fn from_sorted(
        width: Width,
        count: usize,
        keys: impl IntoIterator<Item = KeyBytes>,
    ) -> io::Result<(Self, Box<[u8]>)> {
        if !Self::supports_count(count.max(1)) {
            return Err(invalid("unsupported EF count"));
        }
        let mut keys = keys.into_iter();
        let (min, max) = keys.size_hint();
        if min > count || max.is_some_and(|max| max < count) {
            return Err(invalid("incorrect EF key count"));
        }
        let mut ef = Self::layout_for_width(width, count, COUNT_BYTES)?;
        let key_bytes = width.bytes();
        let mut image = Vec::new();
        image.try_reserve_exact(ef.end)?;
        image.resize(ef.end, 0);
        let (packed, mut tails) = image.split_at_mut(ef.tail_start());
        let mut writer = ef.stream(packed);
        let mut previous: Option<KeyBytes> = None;
        for _ in 0..count {
            let key = keys.next().ok_or_else(|| invalid("missing EF key"))?;
            if previous.is_some_and(|prev| prev[..key_bytes] >= key[..key_bytes]) {
                return Err(invalid("EF keys are not strictly increasing"));
            }
            previous = Some(key);
            writer.write_prefix(prefix(&key), true);
            let (tail, rest) = tails.split_at_mut(key_bytes - PREFIX_BYTES);
            tail.copy_from_slice(&key[PREFIX_BYTES..key_bytes]);
            tails = rest;
        }
        if !writer.finish() || keys.next().is_some() {
            return Err(invalid("incorrect EF key count"));
        }
        drop(keys);
        ef.index_dense_blocks(&mut image)?;
        Ok((ef, image.into_boxed_slice()))
    }

    fn index_dense_blocks(&mut self, image: &mut Vec<u8>) -> io::Result<()> {
        let blocks = (0..self.buckets()).step_by(RESTART_BUCKETS);
        let is_dense = |(start, end): (usize, usize)| end - start > MAX_SPAN_BITS;
        let count = blocks
            .clone()
            .filter(|&k| is_dense(self.restart_span(image, k)))
            .count();
        if count == 0 {
            return Ok(());
        }
        let extra = checked_mul(count, BOUNDS_BYTES)?;
        image.try_reserve_exact(extra)?;
        // Walk forward so restart_span still sees both original bit offsets.
        for bucket in blocks {
            let span = self.restart_span(image, bucket);
            if !is_dense(span) {
                continue;
            }
            let entry = DIRECT + ((image.len() - self.end) / BOUNDS_BYTES) as u32;
            let offset = self.directory + 4 * (bucket / RESTART_BUCKETS);
            image[offset..offset + 4].copy_from_slice(&entry.to_le_bytes());
            let mut ordinal = span.0 - bucket;
            for k in bucket..bucket + RESTART_BUCKETS {
                image.extend_from_slice(&(ordinal as u32).to_le_bytes());
                ordinal += self.bucket_len(image, ordinal + k, 0);
            }
            image.extend_from_slice(&(ordinal as u32).to_le_bytes());
        }
        self.end = image.len();
        self.has_extensions = true;
        Ok(())
    }

    #[inline(never)]
    pub(super) fn direct_bounds(
        &self,
        image: &[u8],
        block: usize,
        bucket: usize,
    ) -> (usize, usize) {
        let end_of_tails = self.tail_start() + self.count * self.tail_bytes();
        let offset = end_of_tails + block * BOUNDS_BYTES + (bucket % RESTART_BUCKETS) * 4;
        (
            read_u32(image, offset) as usize,
            read_u32(image, offset + 4) as usize,
        )
    }

    #[inline]
    pub(crate) fn contains_parts(&self, image: &[u8], x: u64, tail: &[u8]) -> bool {
        debug_assert!(x < super::U && tail.len() == self.tail_bytes());
        let tails = &image[self.tail_start()..];
        self.lookup::<true>(image, x, |i| {
            let start = i * tail.len();
            tails[start..start + tail.len()].cmp(tail)
        })
    }

    /// Return each key with zeroes after its significant bytes.
    pub(crate) fn keys(self, image: &[u8]) -> impl Iterator<Item = KeyBytes> + '_ {
        let tails = &image[self.tail_start()..];
        let key_bytes = self.key_bytes();
        let stride = key_bytes - PREFIX_BYTES;
        self.ranks(image).enumerate().map(move |(ordinal, x)| {
            let start = ordinal * stride;
            let tail = &tails[start..start + stride];
            let mut key = KeyBytes::default();
            key[..PREFIX_BYTES].copy_from_slice(&x.to_be_bytes()[8 - PREFIX_BYTES..]);
            key[PREFIX_BYTES..key_bytes].copy_from_slice(tail);
            key
        })
    }
}

#[cfg(test)]
#[path = "keys_tests.rs"]
mod tests;
