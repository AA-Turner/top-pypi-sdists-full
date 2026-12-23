use super::file_format::KeyEncoding;
use std::borrow::Cow;
use std::collections::{HashMap, HashSet};
use std::fmt;
use std::hash::{Hash, Hasher};
use std::sync::Arc;

use super::shared_id_list_format::IdListImage;

use crate::hashing::IdListFingerprintWidth as Width;

mod build;

/// A packed key’s spelling is available on the stack during a walk.
/// Only a consumer retaining &str needs to populate the image’s spelling cache.
pub(super) enum ImageKey<'image, 'temp> {
    Text(&'image str),
    Packed {
        spelling: &'temp str,
        image: &'image IdListImage,
        index: usize,
    },
}

impl AsRef<str> for ImageKey<'_, '_> {
    fn as_ref(&self) -> &str {
        match self {
            Self::Text(text) => text,
            Self::Packed { spelling, .. } => spelling,
        }
    }
}

impl<'a> ImageKey<'a, '_> {
    fn retain(self) -> &'a str {
        match self {
            Self::Text(text) => text,
            Self::Packed { image, index, .. } => image.cached_packed_key(index),
        }
    }
}

/// Exact membership, with a bounded cumulative delta for immutable bases.
#[derive(Clone)]
pub struct IdListIds {
    storage: Storage,
    // The file encoding belongs to this membership across storage rebuilds.
    encoding: KeyEncoding,
}

impl Default for IdListIds {
    fn default() -> Self {
        Self::for_encoding(KeyEncoding::Legacy)
    }
}

#[derive(Clone)]
enum Storage {
    Owned(OwnedIds),
    Image(Arc<IdListImage>),
    Pending(PendingDelta),
}
impl Default for Storage {
    fn default() -> Self {
        Self::Owned(OwnedIds::default())
    }
}

// Retain the original bytes for borrowed iteration, but hash a fixed-width
// key as one word. This hash is process-local and never written to an image.
#[derive(Clone, Copy, PartialEq, Eq)]
struct InlineKey([u8; 8]);

impl InlineKey {
    fn new(key: &str) -> Option<Self> {
        key.as_bytes().try_into().ok().map(Self)
    }

    fn as_str(&self) -> &str {
        std::str::from_utf8(&self.0).expect("IDs originated as UTF-8")
    }
}

impl Hash for InlineKey {
    #[inline]
    fn hash<H: Hasher>(&self, state: &mut H) {
        state.write_u64(u64::from_ne_bytes(self.0));
    }
}

#[derive(Clone, Default)]
struct OwnedIds<T = String> {
    inline: HashSet<InlineKey, ahash::RandomState>,
    other: HashSet<T>,
}
impl OwnedIds {
    fn contains(&self, key: &str) -> bool {
        match InlineKey::new(key) {
            Some(k) => self.inline.contains(&k),
            None => self.other.contains(key),
        }
    }
    fn iter(&self) -> impl Iterator<Item = &str> {
        self.inline
            .iter()
            .map(InlineKey::as_str)
            .chain(self.other.iter().map(String::as_str))
    }
}

impl<'a, T: Eq + Hash + std::borrow::Borrow<str> + From<&'a str>> OwnedIds<T> {
    fn set_inline(&mut self, key: InlineKey, present: bool) -> bool {
        if present {
            self.inline.insert(key)
        } else {
            self.inline.remove(&key)
        }
    }

    fn set(&mut self, key: &'a str, present: bool) -> bool {
        if let Some(inline) = InlineKey::new(key) {
            self.set_inline(inline, present)
        } else if present {
            self.other.insert(T::from(key))
        } else {
            self.other.remove(key)
        }
    }

    // Owned partitions are independent and have no compaction threshold.
    // Fold runs of edits to the same inline key into one table operation.
    fn replay(&mut self, edits: impl Iterator<Item = (&'a str, bool)>) {
        let mut last = None;
        for (key, present) in edits {
            if let Some(next) = InlineKey::new(key) {
                if let Some((old, op)) = last {
                    if old != next {
                        self.set_inline(old, op);
                    }
                }
                last = Some((next, present));
            } else {
                self.set(key, present);
            }
        }
        if let Some((key, present)) = last {
            self.set_inline(key, present);
        }
    }
}

#[derive(Clone, Default)]
struct DeltaChanges {
    inline: HashMap<InlineKey, bool, ahash::RandomState>,
    other: HashMap<String, bool, ahash::RandomState>,
}
impl DeltaChanges {
    fn get(&self, key: &str) -> Option<bool> {
        match InlineKey::new(key) {
            Some(k) => self.inline.get(&k),
            None => self.other.get(key),
        }
        .copied()
    }
    fn set(&mut self, key: &str, operation: bool) {
        match InlineKey::new(key) {
            Some(k) => {
                self.inline.insert(k, operation);
            }
            None => {
                self.other.insert(key.to_owned(), operation);
            }
        }
    }
    fn remove(&mut self, key: &str) -> bool {
        match InlineKey::new(key) {
            Some(k) => self.inline.remove(&k),
            None => self.other.remove(key),
        }
        .is_some()
    }
    fn len(&self) -> usize {
        self.inline.len() + self.other.len()
    }
    fn iter(&self) -> impl Iterator<Item = (&str, bool)> {
        self.inline
            .iter()
            .map(|(key, op)| (key.as_str(), *op))
            .chain(self.other.iter().map(|(key, op)| (key.as_str(), *op)))
    }
}

#[derive(Clone)]
pub(super) struct PendingDelta {
    base: Arc<IdListImage>,
    changes: DeltaChanges,
    counts: (usize, usize),
    // Once a batch crosses the compaction threshold, reversing an edit
    // cannot cancel the full-base rebuild.
    pub(super) requires_full_base: bool,
}

impl PendingDelta {
    // A pending edit always differs from the base. Repeating it is a
    // no-op, and reversing it removes the override without a base read.
    fn edit(&mut self, key: &str, present: bool) -> bool {
        use std::collections::hash_map::Entry;
        if let Some(inline) = InlineKey::new(key) {
            match self.changes.inline.entry(inline) {
                Entry::Occupied(entry) => {
                    if *entry.get() == present {
                        return false;
                    }
                    entry.remove();
                }
                Entry::Vacant(entry) => {
                    if self.base.contains(key) == present {
                        return false;
                    }
                    entry.insert(present);
                }
            }
        } else if let Some(current) = self.changes.get(key) {
            return current != present && self.changes.remove(key);
        } else {
            if self.base.contains(key) == present {
                return false;
            }
            self.changes.set(key, present);
        }
        true
    }
}

#[derive(Clone, Copy)]
pub(super) enum CompactionPolicy {
    Immediate,
    Batch,
}

const BATCH_DELTA_DIVISOR: usize = 16;
const BATCH_SCRATCH_DIVISOR: usize = 8;

fn batch_compaction_limits(base_memberships: usize) -> (usize, usize) {
    (
        (base_memberships / 8)
            .clamp(1024, 65_536)
            .max(base_memberships / BATCH_DELTA_DIVISOR),
        (base_memberships / BATCH_SCRATCH_DIVISOR).max(1024),
    )
}

impl IdListIds {
    fn key_width(&self) -> Width {
        self.encoding.key_width().unwrap_or(Width::Bits48)
    }
    pub(super) fn for_encoding(encoding: KeyEncoding) -> Self {
        Self {
            encoding,
            storage: Storage::default(),
        }
    }
    pub(super) fn encoding(&self) -> KeyEncoding {
        self.encoding
    }
    fn with_storage(&self, storage: Storage) -> Self {
        Self { storage, ..*self }
    }
    fn repacked(&self, image: IdListImage) -> Self {
        self.with_storage(Storage::Image(image.into()))
    }
    pub fn new() -> Self {
        Self::default()
    }
    #[inline]
    pub fn contains(&self, value: &str) -> bool {
        match &self.storage {
            Storage::Owned(ids) => ids.contains(value),
            Storage::Image(image) => image.contains(value),
            Storage::Pending(p) => p
                .changes
                .get(value)
                .unwrap_or_else(|| p.base.contains(value)),
        }
    }
    pub fn insert(&mut self, value: String) -> bool {
        if let Storage::Owned(ids) = &mut self.storage {
            return match InlineKey::new(&value) {
                Some(key) => ids.inline.insert(key),
                None => ids.other.insert(value),
            };
        }
        self.set(&value, true, CompactionPolicy::Immediate)
    }
    pub fn insert_str(&mut self, value: &str) -> bool {
        self.set(value, true, CompactionPolicy::Immediate)
    }
    pub fn remove(&mut self, value: &str) -> bool {
        self.set(value, false, CompactionPolicy::Immediate)
    }

    /// Try a direct add-only build first. For mixed input, release the
    /// borrowed replay tables before allocating the packed image.
    pub(super) fn try_initial_image<'a>(
        self: &mut Arc<Self>,
        name: &str,
        body: Cow<'a, str>,
    ) -> Result<(), Cow<'a, str>> {
        if !self.is_empty() {
            return Err(body);
        }
        let body = match self.image_from_adds(name, body) {
            Ok(image) => {
                *self = Arc::new(self.repacked(image));
                return Ok(());
            }
            Err(body) => body,
        };
        let Storage::Owned(current) = &self.storage else {
            return Err(body);
        };
        let Some(ids) = self.replay_initial(name, &body) else {
            return Err(body);
        };
        if !ids.is_empty() || current.inline.capacity() != 0 || current.other.capacity() != 0 {
            *self = Arc::new(ids);
        }
        Ok(())
    }

    pub(super) fn replay<'a>(
        &mut self,
        edits: impl Iterator<Item = (&'a str, bool)>,
        policy: CompactionPolicy,
    ) {
        if let Storage::Owned(ids) = &mut self.storage {
            return ids.replay(edits);
        }
        for (key, present) in edits {
            self.set(key, present, policy);
        }
    }

    pub(super) fn set(&mut self, value: &str, present: bool, policy: CompactionPolicy) -> bool {
        let p = match &mut self.storage {
            Storage::Owned(ids) => return ids.set(value, present),
            Storage::Image(base) => {
                if base.contains(value) == present {
                    return false;
                }
                let p = self.make_pending();
                p.changes.set(value, present);
                p
            }
            Storage::Pending(p) => {
                if !p.edit(value, present) {
                    return false;
                }
                p
            }
        };
        let count = if value.len() == 8 {
            &mut p.counts.0
        } else {
            &mut p.counts.1
        };
        if present {
            *count += 1;
        } else {
            *count -= 1;
        }
        let base_len = p.base.len();
        let edits = p.changes.len();
        let shrunk = p.counts.0 + p.counts.1 < base_len / 4;
        let materialize = match policy {
            CompactionPolicy::Immediate => shrunk || edits > (base_len / 8).clamp(1024, 65_536),
            CompactionPolicy::Batch => {
                let (batch_limit, scratch_limit) = batch_compaction_limits(base_len);
                p.requires_full_base |= shrunk || edits > batch_limit;
                edits > scratch_limit
            }
        };
        if materialize {
            if let Some(image) = self.merged_image(None) {
                self.storage = Storage::Image(image.into());
            } else {
                self.materialize();
            }
        }
        true
    }
    fn make_pending(&mut self) -> &mut PendingDelta {
        if let Storage::Image(base) = &self.storage {
            self.storage = Storage::Pending(PendingDelta {
                base: Arc::clone(base),
                changes: DeltaChanges::default(),
                counts: base.partition_counts(),
                requires_full_base: false,
            });
        }
        let Storage::Pending(p) = &mut self.storage else {
            unreachable!()
        };
        p
    }
    fn materialize(&mut self) {
        let (inline, other) = self.partition_counts();
        let mut ids = OwnedIds {
            inline: HashSet::with_capacity_and_hasher(inline, Default::default()),
            other: HashSet::with_capacity(other),
        };
        self.visit_image_keys(
            |key| {
                ids.inline.insert(InlineKey(key));
            },
            |key| {
                ids.other.insert(key.as_ref().to_owned());
            },
        );
        self.storage = Storage::Owned(ids);
    }
    pub fn len(&self) -> usize {
        if let Storage::Image(image) = &self.storage {
            return image.len();
        }
        let (a, b) = self.partition_counts();
        a + b
    }
    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }
    pub(crate) fn partition_counts(&self) -> (usize, usize) {
        match &self.storage {
            Storage::Owned(ids) => (ids.inline.len(), ids.other.len()),
            Storage::Image(image) => image.partition_counts(),
            Storage::Pending(p) => p.counts,
        }
    }
    /// Collect canonical encoder input without converting inline bytes through str.
    /// Public iteration and membership keep their existing behavior.
    pub(super) fn collect_image_keys(&self) -> (Vec<[u8; 8]>, Vec<&str>) {
        let (inline_count, other_count) = self.partition_counts();
        let mut inline = Vec::with_capacity(inline_count);
        let mut other = Vec::with_capacity(other_count);
        self.visit_image_keys(|key| inline.push(key), |key| other.push(key.retain()));
        (inline, other)
    }

    fn visit_image_keys<'a>(
        &'a self,
        mut inline: impl FnMut([u8; 8]),
        mut other: impl FnMut(ImageKey<'a, '_>),
    ) {
        self.all_image_keys(
            |key| {
                inline(key);
                true
            },
            |key| {
                other(key);
                true
            },
        );
    }

    fn all_image_keys<'a>(
        &'a self,
        mut inline: impl FnMut([u8; 8]) -> bool,
        mut other: impl FnMut(ImageKey<'a, '_>) -> bool,
    ) -> bool {
        match &self.storage {
            Storage::Owned(ids) => {
                ids.inline.iter().all(|key| inline(key.0))
                    && ids.other.iter().all(|k| other(ImageKey::Text(k)))
            }
            Storage::Image(image) => image.all_image_keys(inline, other),
            Storage::Pending(p) => {
                let base_matches = p.base.all_image_keys(
                    |key| p.changes.inline.get(&InlineKey(key)) == Some(&false) || inline(key),
                    |key| p.changes.other.get(key.as_ref()) == Some(&false) || other(key),
                );
                base_matches
                    && p.changes
                        .inline
                        .iter()
                        .all(|(key, present)| !*present || inline(key.0))
                    && p.changes
                        .other
                        .iter()
                        .all(|(key, present)| !*present || other(ImageKey::Text(key)))
            }
        }
    }

    fn base_image(&self) -> Option<&Arc<IdListImage>> {
        match &self.storage {
            Storage::Image(image) => Some(image),
            Storage::Pending(p) => Some(&p.base),
            Storage::Owned(_) => None,
        }
    }

    pub fn iter(&self) -> impl Iterator<Item = &str> {
        let iter: Box<dyn Iterator<Item = &str> + '_> = match &self.storage {
            Storage::Owned(ids) => Box::new(ids.iter()),
            Storage::Image(image) => Box::new(image.iter()),
            Storage::Pending(p) => Box::new(
                p.base
                    .iter()
                    .filter(move |key| p.changes.get(key) != Some(false))
                    .chain(p.changes.iter().filter_map(|(key, op)| op.then_some(key))),
            ),
        };
        iter
    }
    pub(super) fn finish_private_batch(self: &mut Arc<Self>, name: &str) {
        if self.is_empty() {
            Arc::make_mut(self).storage = Storage::default();
            return;
        }
        match &self.storage {
            Storage::Image(_) => return,
            Storage::Pending(p) if !p.requires_full_base => {
                if p.changes.len() == 0 {
                    let base = Arc::clone(&p.base);
                    Arc::make_mut(self).storage = Storage::Image(base);
                }
                return;
            }
            Storage::Pending(_) => {
                if let Some(image) = self.merged_image(Some(name)) {
                    *self = Arc::new(self.repacked(image));
                    return;
                }
            }
            _ => {}
        }
        // Keep current storage if encoding fails.
        if let Some(image) = self.build_image(name, self.collect_image_keys()) {
            *Arc::make_mut(self) = self.repacked(image);
        }
    }
    pub(crate) fn from_image(image: IdListImage) -> Self {
        // Only the 48-bit snapshot formats are adopted without replay.
        debug_assert!(image.key_bytes().is_none_or(|n| n == Width::Bits48.bytes()));
        Self {
            encoding: KeyEncoding::Legacy,
            storage: Storage::Image(Arc::new(image)),
        }
    }
    pub(super) fn packed_ef_section(&self) -> Option<&[u8]> {
        match &self.storage {
            Storage::Image(image) if self.key_width() == Width::Bits48 => image.packed_ef_section(),
            _ => None,
        }
    }
    pub(crate) fn mapped_bytes(&self) -> usize {
        self.base_image().map_or(0, |image| image.mapped_bytes())
    }
    pub(crate) fn is_mapped(&self) -> bool {
        self.mapped_bytes() > 0
    }
}
impl PartialEq for IdListIds {
    fn eq(&self, other: &Self) -> bool {
        self.len() == other.len()
            && self.all_image_keys(
                |key| other.contains(std::str::from_utf8(&key).expect("valid inline key")),
                |key| other.contains(key.as_ref()),
            )
    }
}
impl Eq for IdListIds {}
impl fmt::Debug for IdListIds {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("IdListIds")
            .field("len", &self.len())
            .field("mapped", &self.is_mapped())
            .field("mapped_bytes", &self.mapped_bytes())
            .finish()
    }
}
impl FromIterator<String> for IdListIds {
    fn from_iter<T: IntoIterator<Item = String>>(values: T) -> Self {
        let mut ids = Self::new();
        for value in values {
            ids.insert(value);
        }
        ids
    }
}
impl<const N: usize> From<[String; N]> for IdListIds {
    fn from(values: [String; N]) -> Self {
        values.into_iter().collect()
    }
}

#[cfg(test)]
#[path = "pending_ahash_tests.rs"]
mod pending_ahash_tests;

#[cfg(test)]
#[path = "private_id_list_tests.rs"]
mod private_id_list_tests;

#[cfg(test)]
mod tests;
