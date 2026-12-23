use std::borrow::Cow;
use std::fs::File;
use std::io::{self, BufWriter, Write};
use std::ops::Deref;
use std::path::Path;
use std::sync::OnceLock;

use base64::{Engine, prelude::BASE64_STANDARD_NO_PAD as BASE64};
use memmap2::Mmap;
use sha2::{Digest, Sha256};

use super::IdListIds;
use super::id_list_ids::ImageKey;
use crate::elias_fano::packed::{KeyBytes, MAX_KEY_BYTES, PREFIX_BYTES};
use crate::elias_fano::{BuildError, Builder, PreparedSet, packed as elias_fano};
use crate::hashing::IdListFingerprintWidth as Width;
use crate::id_list_snapshot::{self, RECORD_BYTES, additions, decode, encode};

const MAGIC: &[u8; 8] = b"STGIDLS\0";
const VERSION: u32 = 2;
const COMPACT_VERSION: u32 = 3;
const HASH_ALGORITHM: u32 = 2;
const EMPTY: u8 = 0x80;
const GROUP: usize = 16;
pub(super) const HEADER_LEN: usize = 128;

// Measured load factors balance probe length and mapped bytes.
const INLINE_KEYS_PER_GROUP: usize = GROUP * 3 / 4;
const FALLBACK_KEYS_PER_GROUP: usize = GROUP * 5 / 8;

#[derive(Clone, Copy)]
struct Table {
    controls: usize,
    slots: usize,
    capacity: usize,
    count: usize,
}

impl Table {
    fn new(
        start: usize,
        count: usize,
        capacity: usize,
        stride: usize,
    ) -> io::Result<(Self, usize)> {
        if (count == 0) != (capacity == 0)
            || (capacity != 0 && (!capacity.is_multiple_of(GROUP) || count >= capacity))
        {
            return Err(invalid("invalid ID-list hash table capacity"));
        }
        let controls_len = if capacity == 0 {
            0
        } else {
            checked_add(capacity, GROUP)?
        };
        let slots = checked_add(start, controls_len)?;
        let end = checked_add(slots, checked_mul(capacity, stride)?)?;
        Ok((
            Self {
                controls: start,
                slots,
                capacity,
                count,
            },
            end,
        ))
    }

    fn home(self, hash: u64, inline: bool) -> usize {
        if !inline {
            // High-half multiplication selects a bucket without division. Its
            // tag uses low bits, avoiding correlation with this range reduction.
            ((hash as u128 * self.capacity as u128) >> 64) as usize
        } else if self.capacity.is_power_of_two() {
            (hash as usize) & (self.capacity - 1)
        } else {
            (hash % self.capacity as u64) as usize
        }
    }

    fn advance(self, slot: usize, distance: usize) -> usize {
        let next = slot + distance;
        if next >= self.capacity {
            next - self.capacity
        } else {
            next
        }
    }
}

enum ImageBytes {
    Heap(Box<[u8]>),
    Mapped(Mmap),
}

impl Deref for ImageBytes {
    type Target = [u8];
    fn deref(&self) -> &[u8] {
        match self {
            Self::Heap(bytes) => bytes,
            Self::Mapped(map) => map,
        }
    }
}

pub(crate) struct IdListImage {
    map: ImageBytes,
    ef: Option<elias_fano::Ef>,
    iter_keys: OnceLock<Box<[u8]>>,

    inline: Table,
    other: Table,
    blob_start: usize,
}

/// Apply sorted, normalized edits to a sorted base without expanding it.
pub(super) fn merge_edits<K: Ord>(
    base: impl Iterator<Item = K>,
    edits: impl Iterator<Item = (K, bool)>,
) -> impl Iterator<Item = K> {
    let mut base = base.peekable();
    let mut edits = edits.peekable();
    std::iter::from_fn(move || {
        loop {
            let Some((key, _)) = edits.peek() else {
                return base.next();
            };
            if let Some(member) = base.next_if(|member| member < key) {
                return Some(member);
            }
            base.next_if_eq(key);
            let (key, present) = edits.next()?;
            if present {
                return Some(key);
            }
        }
    })
}

fn split_canonical_keys(
    keys: &mut Vec<[u8; 8]>,
) -> io::Result<Option<(elias_fano::Ef, Vec<[u8; 8]>)>> {
    let mut numbers = Vec::new();
    keys.retain(|key| match decode(key) {
        Some(rank) => {
            numbers.push(rank.to_ne_bytes());
            false
        }
        None => true,
    });
    if elias_fano::Ef::supports_count(numbers.len()) {
        numbers.sort_unstable_by_key(|word| u64::from_ne_bytes(*word));
        if let Some(ef) = elias_fano::Ef::for_sorted_ranks(&numbers)? {
            return Ok(Some((ef, numbers)));
        }
    }
    keys.extend(
        numbers
            .into_iter()
            .map(|word| encode(u64::from_ne_bytes(word))),
    );
    Ok(None)
}

impl IdListImage {
    /// Adopt a fully validated portable EF section. It contains only canonical
    /// keys, so the local hash partitions are empty and no replay is needed.
    pub(super) fn from_ef_v1_snapshot(bytes: Vec<u8>, raw_end: u64) -> io::Result<Self> {
        let ef = id_list_snapshot::decode_v1(&bytes, raw_end)
            .map_err(|err| io::Error::new(io::ErrorKind::InvalidData, err))?
            .into_layout();
        Self::from_packed(ef, bytes.into_boxed_slice())
    }

    pub(super) fn from_sorted(
        width: Width,
        count: usize,
        keys: impl IntoIterator<Item = KeyBytes>,
    ) -> io::Result<Self> {
        let (ef, bytes) = elias_fano::Ef::from_sorted(width, count, keys)?;
        Self::from_packed(ef, bytes)
    }

    fn from_packed(ef: elias_fano::Ef, bytes: Box<[u8]>) -> io::Result<Self> {
        let (empty, end) = Table::new(bytes.len(), 0, 0, 8)?;
        Ok(Self {
            map: ImageBytes::Heap(bytes),
            ef: Some(ef),
            iter_keys: OnceLock::new(),
            inline: empty,
            other: empty,
            blob_start: end,
        })
    }

    pub(super) fn key_bytes(&self) -> Option<usize> {
        self.ef.as_ref().map(elias_fano::Ef::key_bytes)
    }

    pub(super) fn packed_keys(&self) -> impl Iterator<Item = KeyBytes> + '_ {
        self.ef.into_iter().flat_map(|ef| ef.keys(&self.map))
    }

    pub(super) fn packed_ef_section(&self) -> Option<&[u8]> {
        if self.inline.count != 0 || self.other.count != 0 {
            return None;
        }
        self.ef?.encoded_section(&self.map)
    }

    pub(super) fn open(path: &Path, namespace: &[u8; 32], name: &str) -> io::Result<Self> {
        let file = File::open(path)?;
        // SAFETY: Trusted workers publish fresh files by rename and never modify mapped inodes.
        let map = unsafe { Mmap::map(&file)? };
        let view = Self::parse(ImageBytes::Mapped(map), namespace, name)?;
        if let Some(ef) = view.ef {
            ef.validate_blocks(&view.map)?;
        }
        let blob_len = view.map.len() - view.blob_start;
        view.validate_table(view.inline, true, blob_len)?;
        view.validate_table(view.other, false, blob_len)?;
        Ok(view)
    }

    pub(super) fn build_heap(
        namespace: &[u8; 32],
        name: &str,
        keys: (Vec<[u8; 8]>, Vec<&str>),
    ) -> io::Result<Self> {
        let mut bytes = Vec::new();
        encode_image(&mut bytes, namespace, name, keys, true)?;
        // The encoder just constructed these tables. Only external mappings
        // need the full walk and content digest before use.
        Self::parse(ImageBytes::Heap(bytes.into_boxed_slice()), namespace, name)
    }

    /// The caller has an empty base. A rejected changeset goes through the ordinary parser.
    pub(super) fn try_heap_from_adds<'a>(
        namespace: &[u8; 32],
        name: &str,
        body: Cow<'a, str>,
    ) -> Result<Self, Cow<'a, str>> {
        const MIN_DIRECT_ADDS: usize = 1_000;
        let count = body.len() / RECORD_BYTES;
        if count < MIN_DIRECT_ADDS || !body.len().is_multiple_of(RECORD_BYTES) {
            return Err(body);
        }

        // Owned logs already provide a sort buffer. For large borrowed logs,
        // check the whole run while counting buckets, before allocating ranks.
        if count > 1 << 21 && matches!(body, Cow::Borrowed(_)) {
            let budget = (32 << 20).min(count * 6).max(Builder::narrow_bytes(count));
            match Builder::new(budget).prepare(additions(body.as_bytes()), count) {
                Err(BuildError::TooFewRanks) => return Err(body),
                Ok(set) => {
                    if let Some(image) = Self::pack_borrowed_adds(namespace, name, set) {
                        return Ok(image);
                    }
                }
                // Keep the ordinary density and size fallbacks below.
                Err(_) => {}
            }
        }
        if additions(body.as_bytes()).count() != count {
            return Err(body);
        }
        // Eight-byte ranks fit behind the next unread ten-byte record.
        let mut bytes = body.into_owned().into_bytes();
        for i in 0..count {
            let start = i * RECORD_BYTES + 1;
            let key = bytes[start..start + 8].try_into().unwrap();
            let rank = decode(key).expect("validated canonical key");
            bytes[i * 8..i * 8 + 8].copy_from_slice(&rank.to_ne_bytes());
        }
        let (numbers, _) = bytes[..count * 8].as_chunks_mut::<8>();
        numbers.sort_unstable_by_key(|word| u64::from_ne_bytes(*word));
        let mut distinct = 1;
        for i in 1..count {
            if numbers[i] != numbers[distinct - 1] {
                numbers[distinct] = numbers[i];
                distinct += 1;
            }
        }
        if let Ok(image) = Self::heap_from_sorted_ranks(namespace, name, &numbers[..distinct]) {
            return Ok(image);
        }
        // Encoding failed. Expand backwards to recover a replay of the same set.
        // The adapter advances the cursor by the original download length.
        bytes.truncate(distinct * RECORD_BYTES);
        for i in (0..distinct).rev() {
            let rank = u64::from_ne_bytes(bytes[i * 8..i * 8 + 8].try_into().unwrap());
            let line = &mut bytes[i * RECORD_BYTES..(i + 1) * RECORD_BYTES];
            line[0] = b'+';
            line[1..9].copy_from_slice(&encode(rank));
            line[9] = b'\n';
        }
        Err(Cow::Owned(
            String::from_utf8(bytes).expect("canonical add records"),
        ))
    }

    fn pack_borrowed_adds(namespace: &[u8; 32], name: &str, set: PreparedSet) -> Option<Self> {
        let mut bytes = vec![0; HEADER_LEN.checked_add(set.encoded_len())?];
        let (mut header, section) = bytes.split_at_mut(HEADER_LEN);
        write_header(&mut header, namespace, name, COMPACT_VERSION, [0; 5]).ok()?;
        set.encode_into_zeroed(section).ok()?;
        Self::parse(ImageBytes::Heap(bytes.into_boxed_slice()), namespace, name).ok()
    }

    /// Compact a canonical private EF base using only the normalized edits as scratch.
    /// A mixed or overly dense result goes through the general image builder.
    pub(super) fn try_merge_heap<'a>(
        &self,
        name: &str,
        count: usize,
        changes: impl ExactSizeIterator<Item = (&'a [u8; 8], bool)>,
    ) -> Option<Self> {
        let base = self.ef?;
        if base.encoded_section(&self.map).is_none()
            || self.inline.count != 0
            || self.other.count != 0
        {
            return None;
        }
        let layout = elias_fano::Ef::layout(count, 8).ok()?;
        let mut edits = Vec::new();
        edits.try_reserve_exact(changes.len()).ok()?;
        for (key, present) in changes {
            edits.push(elias_fano::RankEdit::new(decode(key)?, present));
        }
        edits.sort_unstable();
        if base.density_rejects_edits(&self.map, layout, &edits) {
            return None;
        }

        let namespace = &[0; 32];
        let length = checked_add(HEADER_LEN, layout.end).ok()?;
        let mut bytes = Vec::new();
        bytes.try_reserve_exact(length).ok()?;
        write_header(&mut bytes, namespace, name, COMPACT_VERSION, [0; 5]).ok()?;
        bytes.resize(length, 0);
        let mut output = layout.stream(&mut bytes[HEADER_LEN..]);
        let edits = edits.into_iter().map(|edit| (edit.rank(), edit.present()));
        let wrote_all = merge_edits(base.ranks(&self.map), edits).all(|rank| output.push(rank));
        if wrote_all && output.finish() {
            Self::parse(ImageBytes::Heap(bytes.into_boxed_slice()), namespace, name).ok()
        } else {
            None
        }
    }

    fn heap_from_sorted_ranks(
        namespace: &[u8; 32],
        name: &str,
        ranks: &[[u8; 8]],
    ) -> io::Result<Self> {
        let mut map = Vec::new();
        if let Some(ef) = elias_fano::Ef::for_sorted_ranks(ranks)? {
            write_header(&mut map, namespace, name, COMPACT_VERSION, [0; 5])?;
            map.write_ef(ef, ranks, 0)?;
        } else {
            // Use the ordinary v2 hash image when the EF density guard rejects the set.
            let keys = ranks
                .iter()
                .map(|word| encode(u64::from_ne_bytes(*word)))
                .collect();
            encode_image(&mut map, namespace, name, (keys, Vec::new()), false)?;
        }
        Self::parse(ImageBytes::Heap(map.into_boxed_slice()), namespace, name)
    }

    fn parse(map: ImageBytes, namespace: &[u8; 32], name: &str) -> io::Result<Self> {
        let length = map.len();
        if length < HEADER_LEN {
            return Err(invalid("truncated ID-list header"));
        }
        let ef = match read_u32(&map, 8) {
            VERSION => None,
            COMPACT_VERSION if length >= HEADER_LEN + 8 => Some(elias_fano::Ef::layout(
                to_usize(read_u64(&map, HEADER_LEN))?,
                HEADER_LEN + 8,
            )?),
            _ => return Err(invalid("unsupported ID-list file version")),
        };
        let tables_start = ef.map_or(HEADER_LEN, |e| e.end);
        if &map[..8] != MAGIC
            || read_u32(&map, 12) != 0
            || read_u32(&map, 120) != HASH_ALGORITHM
            || read_u32(&map, 124) != 0
        {
            return Err(invalid("unsupported ID-list file format"));
        }
        if &map[16..48] != namespace || map[48..80] != digest(name.as_bytes()) {
            return Err(invalid("ID-list file identity mismatch"));
        }
        let inline_count = to_usize(read_u64(&map, 80))?;
        let other_count = to_usize(read_u64(&map, 88))?;
        checked_add(
            checked_add(inline_count, other_count)?,
            ef.map_or(0, |e| e.count),
        )?;
        let blob_len = to_usize(read_u64(&map, 96))?;
        let (inline, end) = Table::new(
            tables_start,
            inline_count,
            to_usize(read_u64(&map, 104))?,
            8,
        )?;
        let (other, blob_start) = Table::new(end, other_count, to_usize(read_u64(&map, 112))?, 16)?;
        checked_add(inline.capacity, other.capacity)?;
        if checked_add(blob_start, blob_len)? != map.len() {
            return Err(invalid("ID-list file length does not match its header"));
        }
        let view = Self {
            map,

            ef,
            iter_keys: OnceLock::new(),
            inline,
            other,
            blob_start,
        };
        Ok(view)
    }

    fn validate_table(&self, table: Table, inline: bool, blob_len: usize) -> io::Result<()> {
        if table.capacity == 0 {
            return Ok(());
        }
        if self.map[table.controls..table.controls + GROUP]
            != self.map[table.controls + table.capacity..table.controls + table.capacity + GROUP]
        {
            return Err(invalid("invalid ID-list mirrored controls"));
        }
        let mut count = 0;
        for slot in 0..table.capacity {
            let control = self.map[table.controls + slot];
            if control == EMPTY {
                continue;
            }
            if control & EMPTY != 0 {
                return Err(invalid("invalid ID-list control byte"));
            }
            if !inline {
                let start = to_usize(read_u64(&self.map, table.slots + slot * 16))?;
                let len = to_usize(read_u64(&self.map, table.slots + slot * 16 + 8))?;
                if len == 8 || checked_add(start, len)? > blob_len {
                    return Err(invalid("invalid ID-list string bounds"));
                }
            }
            let bytes = self.slot_bytes(table, slot, inline);
            if inline && self.ef.is_some() && bytes.try_into().ok().and_then(decode).is_some() {
                return Err(invalid("canonical EF key found in raw-eight fallback"));
            }
            std::str::from_utf8(bytes).map_err(|_| invalid("invalid ID-list UTF-8"))?;
            count += 1;
        }
        if count != table.count {
            return Err(invalid("ID-list occupied count mismatch"));
        }
        Ok(())
    }

    pub(crate) fn len(&self) -> usize {
        let (a, b) = self.partition_counts();
        a + b
    }
    pub(super) fn partition_counts(&self) -> (usize, usize) {
        match self.ef {
            Some(ef) if ef.tail_bytes() == 0 => (self.inline.count + ef.count, self.other.count),
            Some(ef) => (self.inline.count, self.other.count + ef.count),
            None => (self.inline.count, self.other.count),
        }
    }

    pub(crate) fn mapped_bytes(&self) -> usize {
        match &self.map {
            ImageBytes::Mapped(map) => map.len(),
            ImageBytes::Heap(_) => 0,
        }
    }

    pub(super) fn content_digest(&self) -> [u8; 32] {
        digest(&self.map)
    }

    /// Test keys by value, stopping at the first mismatch without filling the spelling cache.
    pub(super) fn all_image_keys<'a>(
        &'a self,
        mut inline: impl FnMut([u8; 8]) -> bool,
        mut other: impl FnMut(ImageKey<'a, '_>) -> bool,
    ) -> bool {
        if let Some(ef) = self.ef {
            if ef.tail_bytes() == 0 {
                if !ef.ranks(&self.map).all(|v| inline(encode(v))) {
                    return false;
                }
            } else {
                let mut buf = [0; 24];
                for (index, key) in ef.keys(&self.map).enumerate() {
                    let n = BASE64
                        .encode_slice(&key[..ef.key_bytes()], &mut buf)
                        .expect("Base64 stride");
                    let spelling = std::str::from_utf8(&buf[..n]).expect("ASCII Base64");
                    if !other(ImageKey::Packed {
                        spelling,
                        image: self,
                        index,
                    }) {
                        return false;
                    }
                }
            }
        }
        let controls = &self.map[self.inline.controls..self.inline.controls + self.inline.capacity];
        let slots = &self.map[self.inline.slots..self.inline.slots + self.inline.capacity * 8];
        for (control, bytes) in controls.iter().zip(slots.chunks_exact(8)) {
            if *control != EMPTY && !inline(bytes.try_into().expect("fixed-size inline slot")) {
                return false;
            }
        }
        for slot in 0..self.other.capacity {
            if self.map[self.other.controls + slot] != EMPTY {
                let key = std::str::from_utf8(self.slot_bytes(self.other, slot, false))
                    .expect("mapped ID-list UTF-8 was validated");
                if !other(ImageKey::Text(key)) {
                    return false;
                }
            }
        }
        true
    }

    pub(super) fn slot_capacity(&self) -> usize {
        self.inline.capacity + self.other.capacity
    }

    pub(super) fn iter(&self) -> impl Iterator<Item = &str> {
        let mut cursor = 0;
        std::iter::from_fn(move || self.next(&mut cursor))
    }

    /// The cursor addresses physical slots, not a dense member ordinal. This
    /// keeps iteration linear without retaining an ordinal-to-slot index.
    pub(crate) fn next<'a>(&'a self, cursor: &mut usize) -> Option<&'a str> {
        while *cursor < self.inline.capacity + self.other.capacity {
            let current = *cursor;
            *cursor += 1;
            let (table, slot, inline) = if current < self.inline.capacity {
                (self.inline, current, true)
            } else {
                (self.other, current - self.inline.capacity, false)
            };
            if self.map[table.controls + slot] != EMPTY {
                return Some(
                    std::str::from_utf8(self.slot_bytes(table, slot, inline))
                        .expect("mapped ID-list UTF-8 was validated"),
                );
            }
        }
        if let Some(ef) = self.ef {
            let i = *cursor - self.slot_capacity();
            if i < ef.count {
                *cursor += 1;
                return Some(self.cached_packed_key(i));
            }
        }
        None
    }

    // Only APIs that lend &str need a stable spelling for each packed key.
    pub(super) fn cached_packed_key(&self, index: usize) -> &str {
        let ef = self.ef.expect("packed key");
        let byte_len = ef.key_bytes();
        let stride = (byte_len * 8).div_ceil(6);
        let keys = self.iter_keys.get_or_init(|| {
            let mut keys = vec![0; stride * ef.count];
            for (dst, key) in keys.chunks_exact_mut(stride).zip(ef.keys(&self.map)) {
                BASE64
                    .encode_slice(&key[..byte_len], dst)
                    .expect("Base64 stride");
            }
            keys.into_boxed_slice()
        });
        std::str::from_utf8(&keys[index * stride..][..stride]).expect("ASCII Base64")
    }

    pub(crate) fn contains(&self, value: &str) -> bool {
        // Keep the decoder buffers out of the dispatcher. Each arm can tail-call
        // the search chosen by the builder.
        match &self.ef {
            Some(ef) if ef.uses_rank_lookup() => self.contains_snapshot(ef, value),
            Some(ef) => self.contains_suffix(ef, value),
            None => self.contains_hash(value),
        }
    }

    #[inline(never)]
    fn contains_snapshot(&self, ef: &elias_fano::Ef, value: &str) -> bool {
        match value.as_bytes().try_into().ok().and_then(decode) {
            Some(rank) => ef.contains_snapshot_rank(&self.map, rank),
            None => self.contains_hash(value),
        }
    }

    #[inline(never)]
    fn contains_suffix(&self, ef: &elias_fano::Ef, value: &str) -> bool {
        debug_assert!(self.inline.count == 0 && self.other.count == 0);
        let Some((head, rest)) = value.as_bytes().split_first_chunk::<8>() else {
            return false;
        };
        let Some(rank) = decode(head) else {
            return false;
        };
        let mut buf = [0; MAX_KEY_BYTES - PREFIX_BYTES];
        let Some(tail) = buf.get_mut(..ef.tail_bytes()) else {
            return false;
        };
        BASE64.decode_slice(rest, tail) == Ok(tail.len())
            && ef.contains_parts(&self.map, rank, tail)
    }

    #[inline(never)]
    fn contains_hash(&self, value: &str) -> bool {
        let inline = value.len() == 8;
        self.find_slot(
            if inline { self.inline } else { self.other },
            value.as_bytes(),
            inline,
        )
        .is_some()
    }

    fn slot_bytes(&self, table: Table, slot: usize, inline: bool) -> &[u8] {
        if inline {
            &self.map[table.slots + slot * 8..table.slots + (slot + 1) * 8]
        } else {
            let start = self.blob_start + read_u64(&self.map, table.slots + slot * 16) as usize;
            let len = read_u64(&self.map, table.slots + slot * 16 + 8) as usize;
            &self.map[start..start + len]
        }
    }

    fn find_slot(&self, table: Table, value: &[u8], inline: bool) -> Option<usize> {
        self.find_slot_hashed(table, value, inline, stable_hash(value))
    }

    fn find_slot_hashed(
        &self,
        table: Table,
        value: &[u8],
        inline: bool,
        hash: u64,
    ) -> Option<usize> {
        if table.capacity == 0 {
            return None;
        }
        let mut group = table.home(hash, inline);
        for _ in 0..table.capacity / GROUP {
            let (mut matches, empty) =
                group_masks(&self.map, table.controls + group, fingerprint(hash, inline));
            while matches != 0 {
                let slot = table.advance(group, matches.trailing_zeros() as usize);
                if self.slot_bytes(table, slot, inline) == value {
                    return Some(slot);
                }
                matches &= matches - 1;
            }
            if empty != 0 {
                return None;
            }
            group = table.advance(group, GROUP);
        }
        None
    }
}

/// Algorithm 2 is fixed for this file format: SplitMix64's avalanche on an
/// eight-byte little-endian key. Other lengths use a length-dependent initial
/// state and, for keys of at least 32 bytes, four independent lanes for 32-byte
/// stripes, initialized directly from the length and fixed seed. Remaining
/// full words feed successive lanes; the partial tail has an independent mix
/// and rotation before the final merge. This avoids a serial tail dependency.
/// Do not substitute a platform-selected or random hasher.
pub(super) fn stable_hash(bytes: &[u8]) -> u64 {
    const SEED: u64 = 0x9e37_79b9_7f4a_7c15;
    if bytes.len() == 8 {
        return mix(read_u64(bytes, 0) ^ SEED);
    }
    let mut hash = bytes.len() as u64 ^ SEED;
    if bytes.len() < 32 {
        hash = mix(hash);
        let mut chunks = bytes.chunks_exact(8);
        for chunk in &mut chunks {
            hash = mix(hash ^ read_u64(chunk, 0));
        }
        let tail_len = chunks.remainder().len();
        let tail = if tail_len == 0 {
            0
        } else if bytes.len() >= 8 {
            // The final word is entirely inside the input. Discard its already
            // consumed prefix to obtain the same zero-padded little-endian tail.
            read_u64(bytes, bytes.len() - 8) >> ((8 - tail_len) * 8)
        } else if tail_len >= 4 {
            // Overlapping bytes occupy the same bit positions and agree, so OR
            // reconstructs the zero-padded word using only in-bounds scalar loads.
            u64::from(read_u32(bytes, 0))
                | (u64::from(read_u32(bytes, tail_len - 4)) << ((tail_len - 4) * 8))
        } else if tail_len >= 2 {
            u64::from(u16::from_le_bytes([bytes[0], bytes[1]]))
                | (u64::from(u16::from_le_bytes([
                    bytes[tail_len - 2],
                    bytes[tail_len - 1],
                ])) << ((tail_len - 2) * 8))
        } else {
            u64::from(bytes[0])
        };
        return mix(hash ^ tail);
    }

    let mut lanes = [
        hash,
        hash ^ 0xbf58_476d_1ce4_e5b9,
        hash ^ 0x94d0_49bb_1331_11eb,
        hash ^ 0xd6e8_feb8_6659_fd93,
    ];
    let mut stripes = bytes.chunks_exact(32);
    for stripe in &mut stripes {
        lanes[0] = mix(lanes[0] ^ read_u64(stripe, 0));
        lanes[1] = mix(lanes[1] ^ read_u64(stripe, 8));
        lanes[2] = mix(lanes[2] ^ read_u64(stripe, 16));
        lanes[3] = mix(lanes[3] ^ read_u64(stripe, 24));
    }
    let remainder = stripes.remainder();
    let words = remainder.len() / 8;
    if words >= 1 {
        lanes[0] = mix(lanes[0] ^ read_u64(remainder, 0));
    }
    if words >= 2 {
        lanes[1] = mix(lanes[1] ^ read_u64(remainder, 8));
    }
    if words >= 3 {
        lanes[2] = mix(lanes[2] ^ read_u64(remainder, 16));
    }
    let tail_len = remainder.len() % 8;
    let tail_hash = if tail_len != 0 {
        let tail = read_u64(bytes, bytes.len() - 8) >> ((8 - tail_len) * 8);
        // Independent partial-word lane; reuse an existing fixed domain constant.
        mix(hash ^ tail ^ 0xd6e8_feb8_6659_fd93)
    } else {
        0
    };
    mix(hash
        ^ lanes[0]
        ^ lanes[1].rotate_left(13)
        ^ lanes[2].rotate_left(29)
        ^ lanes[3].rotate_left(47)
        ^ tail_hash.rotate_left(37))
}

fn mix(mut value: u64) -> u64 {
    value = (value ^ (value >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
    value = (value ^ (value >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
    value ^ (value >> 31)
}
fn fingerprint(hash: u64, inline: bool) -> u8 {
    if inline {
        (hash >> 57) as u8
    } else {
        (hash & 0x7f) as u8
    }
}

#[cfg(target_arch = "x86_64")]
fn group_masks(bytes: &[u8], start: usize, fingerprint: u8) -> (u16, u16) {
    use std::arch::x86_64::{_mm_cmpeq_epi8, _mm_loadu_si128, _mm_movemask_epi8, _mm_set1_epi8};
    // SSE2 is part of x86_64. Every caller supplies a full group, including the
    // mirrored suffix when the probe straddles the table's end.
    let group = &bytes[start..start + GROUP];
    unsafe {
        let values = _mm_loadu_si128(group.as_ptr().cast());
        let matches = _mm_movemask_epi8(_mm_cmpeq_epi8(values, _mm_set1_epi8(fingerprint as i8)));
        let empty = _mm_movemask_epi8(_mm_cmpeq_epi8(values, _mm_set1_epi8(EMPTY as i8)));
        (matches as u16, empty as u16)
    }
}
#[cfg(not(target_arch = "x86_64"))]
fn group_masks(bytes: &[u8], start: usize, fingerprint: u8) -> (u16, u16) {
    let mut matches = 0;
    let mut empty = 0;
    for (bit, control) in bytes[start..start + GROUP].iter().enumerate() {
        matches |= u16::from(*control == fingerprint) << bit;
        empty |= u16::from(*control == EMPTY) << bit;
    }
    (matches, empty)
}

/// A canonical insertion order gives unchanged contents the same image digest.
/// Build scratch consists of sorted key references/inline keys and hash slots;
/// readers retain only the mapping and its fixed-size header metadata.
pub(super) fn write_list_with_format(
    file: &mut File,
    namespace: &[u8; 32],
    name: &str,
    ids: &IdListIds,
    compact: bool,
) -> io::Result<String> {
    let mut hashed = HashingWriter {
        file,
        digest: Sha256::new(),
    };
    let mut writer = BufWriter::with_capacity(64 * 1024, &mut hashed);
    if let Some(section) = ids.packed_ef_section().filter(|_| compact) {
        // A v3 base with empty hash partitions is the local header followed by
        // exactly the validated wire section, including its count and read padding.
        write_header(&mut writer, namespace, name, COMPACT_VERSION, [0; 5])?;
        writer.write_all(section)?;
    } else {
        encode_image(
            &mut writer,
            namespace,
            name,
            ids.collect_image_keys(),
            compact,
        )?;
    }
    writer.flush()?;
    drop(writer);
    Ok(hex(&hashed.digest.finalize()))
}

/// Heap images pack directly into their final allocation. Files buffer only
/// the EF section and stream the remaining tables to the existing writer.
trait ImageWriter: Write {
    fn write_ef(
        &mut self,
        ef: elias_fano::Ef,
        numbers: &[[u8; 8]],
        table_bytes: usize,
    ) -> io::Result<()>;
}

impl ImageWriter for Vec<u8> {
    fn write_ef(
        &mut self,
        ef: elias_fano::Ef,
        numbers: &[[u8; 8]],
        table_bytes: usize,
    ) -> io::Result<()> {
        let start = self.len();
        self.try_reserve_exact(checked_add(ef.end, table_bytes)?)
            .map_err(io::Error::other)?;
        self.resize(checked_add(start, ef.end)?, 0);
        ef.pack(numbers, &mut self[start..]);
        Ok(())
    }
}

impl<W: Write> ImageWriter for BufWriter<W> {
    fn write_ef(
        &mut self,
        ef: elias_fano::Ef,
        numbers: &[[u8; 8]],
        _table_bytes: usize,
    ) -> io::Result<()> {
        let mut section = vec![0; ef.end];
        ef.pack(numbers, &mut section);
        self.write_all(&section)
    }
}

fn encode_image(
    writer: &mut impl ImageWriter,
    namespace: &[u8; 32],
    name: &str,
    keys: (Vec<[u8; 8]>, Vec<&str>),
    compact: bool,
) -> io::Result<()> {
    let (mut inline, mut other) = keys;
    let packed = if compact {
        split_canonical_keys(&mut inline)?
    } else {
        None
    };
    let inline_count = inline.len();
    inline.sort_unstable();
    other.sort_unstable();
    let inline_capacity = checked_mul(inline_count.div_ceil(INLINE_KEYS_PER_GROUP), GROUP)?;
    let other_capacity = checked_mul(other.len().div_ceil(FALLBACK_KEYS_PER_GROUP), GROUP)?;
    let blob_len = other
        .iter()
        .try_fold(0, |len, key| checked_add(len, key.len()))?;
    write_header(
        writer,
        namespace,
        name,
        if packed.is_some() {
            COMPACT_VERSION
        } else {
            VERSION
        },
        [
            inline_count as u64,
            other.len() as u64,
            blob_len as u64,
            inline_capacity as u64,
            other_capacity as u64,
        ],
    )?;
    if let Some((ef, numbers)) = packed {
        // Table offsets are relative to the end of the EF section.
        let (_, end) = Table::new(0, inline_count, inline_capacity, 8)?;
        let (_, end) = Table::new(end, other.len(), other_capacity, 16)?;
        writer.write_ef(ef, &numbers, checked_add(end, blob_len)?)?;
    }

    let mut inline_controls = controls(inline_capacity)?;
    let mut inline_slots = vec![[0u8; 8]; inline_capacity];
    for value in inline {
        let slot = insert_slot(
            &mut inline_controls,
            inline_capacity,
            stable_hash(&value),
            true,
        )?;
        inline_slots[slot] = value;
    }
    let mut other_controls = controls(other_capacity)?;
    let mut other_slots = vec![[0u64; 2]; other_capacity];
    let mut offset = 0u64;
    for value in &other {
        let slot = insert_slot(
            &mut other_controls,
            other_capacity,
            stable_hash(value.as_bytes()),
            false,
        )?;
        other_slots[slot] = [offset, value.len() as u64];
        offset += value.len() as u64;
    }
    writer.write_all(&inline_controls)?;
    for value in inline_slots {
        writer.write_all(&value)?;
    }
    writer.write_all(&other_controls)?;
    for [offset, len] in other_slots {
        writer.write_all(&offset.to_le_bytes())?;
        writer.write_all(&len.to_le_bytes())?;
    }
    for value in other {
        writer.write_all(value.as_bytes())?;
    }
    Ok(())
}

fn write_header(
    writer: &mut impl Write,
    namespace: &[u8; 32],
    name: &str,
    version: u32,
    counts: [u64; 5],
) -> io::Result<()> {
    writer.write_all(MAGIC)?;
    writer.write_all(&version.to_le_bytes())?;
    writer.write_all(&0u32.to_le_bytes())?;
    writer.write_all(namespace)?;
    writer.write_all(&digest(name.as_bytes()))?;
    for number in counts {
        writer.write_all(&number.to_le_bytes())?;
    }
    writer.write_all(&HASH_ALGORITHM.to_le_bytes())?;
    writer.write_all(&0u32.to_le_bytes())
}

fn controls(capacity: usize) -> io::Result<Vec<u8>> {
    Ok(vec![
        EMPTY;
        if capacity == 0 {
            0
        } else {
            checked_add(capacity, GROUP)?
        }
    ])
}
fn insert_slot(controls: &mut [u8], capacity: usize, hash: u64, inline: bool) -> io::Result<usize> {
    let table = Table {
        controls: 0,
        slots: 0,
        capacity,
        count: 0,
    };
    let mut group = table.home(hash, inline);
    for _ in 0..capacity / GROUP {
        let (_, empty) = group_masks(controls, group, fingerprint(hash, inline));
        if empty != 0 {
            let slot = table.advance(group, empty.trailing_zeros() as usize);
            controls[slot] = fingerprint(hash, inline);
            if slot < GROUP {
                controls[capacity + slot] = fingerprint(hash, inline);
            }
            return Ok(slot);
        }
        group = table.advance(group, GROUP);
    }
    Err(invalid("ID-list hash table is full"))
}

struct HashingWriter<'a> {
    file: &'a mut File,
    digest: Sha256,
}
impl Write for HashingWriter<'_> {
    fn write(&mut self, bytes: &[u8]) -> io::Result<usize> {
        let written = self.file.write(bytes)?;
        self.digest.update(&bytes[..written]);
        Ok(written)
    }
    fn flush(&mut self) -> io::Result<()> {
        self.file.flush()
    }
}
pub(super) fn digest(bytes: &[u8]) -> [u8; 32] {
    Sha256::digest(bytes).into()
}
pub(super) fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|byte| format!("{byte:02x}")).collect()
}
pub(super) fn invalid(message: &str) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidData, message)
}
fn read_u32(bytes: &[u8], offset: usize) -> u32 {
    u32::from_le_bytes(bytes[offset..offset + 4].try_into().unwrap())
}
fn read_u64(bytes: &[u8], offset: usize) -> u64 {
    u64::from_le_bytes(bytes[offset..offset + 8].try_into().unwrap())
}
fn to_usize(value: u64) -> io::Result<usize> {
    usize::try_from(value).map_err(|_| invalid("ID-list offset exceeds platform bounds"))
}
pub(super) fn checked_add(a: usize, b: usize) -> io::Result<usize> {
    a.checked_add(b)
        .ok_or_else(|| invalid("ID-list offset overflow"))
}
fn checked_mul(a: usize, b: usize) -> io::Result<usize> {
    a.checked_mul(b)
        .ok_or_else(|| invalid("ID-list offset overflow"))
}

#[cfg(test)]
#[path = "shared_id_list_collection_tests.rs"]
mod collection_tests;

#[cfg(test)]
#[path = "elias_fano_tests.rs"]
mod elias_fano_tests;

#[cfg(test)]
#[path = "__tests__/shared_id_list_format_tests.rs"]
pub(super) mod tests;
