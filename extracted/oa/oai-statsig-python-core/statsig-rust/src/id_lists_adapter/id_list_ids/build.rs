use super::super::{
    id_list::edits,
    shared_id_list_format::{IdListImage, merge_edits},
};
use super::{IdListIds, OwnedIds, Storage};
use crate::elias_fano::packed::KeyBytes;
use crate::hashing::IdListFingerprintWidth as Width;
use ahash::AHashSet;
use base64::{Engine, prelude::BASE64_STANDARD_NO_PAD};
use std::borrow::Cow;

fn decode_key<const N: usize>(byte_len: usize, key: impl AsRef<[u8]>) -> Option<[u8; N]> {
    let mut rank = [0; N];
    (BASE64_STANDARD_NO_PAD.decode_slice(key, &mut rank) == Ok(byte_len)).then_some(rank)
}

fn from_keys(
    width: Width,
    count: usize,
    keys: impl Iterator<Item = impl AsRef<[u8]>>,
) -> Option<IdListImage> {
    use Width::*;
    fn pack<const N: usize>(
        width: Width,
        count: usize,
        keys: impl Iterator<Item = impl AsRef<[u8]>>,
    ) -> Option<IdListImage> {
        let mut ranks = Vec::with_capacity(count);
        for key in keys {
            ranks.push(decode_key::<N>(width.bytes(), key)?);
        }
        ranks.sort_unstable();
        ranks.dedup();
        let n = ranks.len();
        // Store significant bytes in scratch. Only pad while writing the image.
        let padded = ranks.into_iter().map(|rank| {
            let mut key = KeyBytes::default();
            key[..N].copy_from_slice(&rank);
            key
        });
        IdListImage::from_sorted(width, n, padded).ok()
    }
    match width {
        Bits48 => None,
        Bits64 => pack::<{ Bits64.bytes() }>(width, count, keys),
        Bits128 => pack::<{ Bits128.bytes() }>(width, count, keys),
        Bits144 => pack::<{ Bits144.bytes() }>(width, count, keys),
    }
}

impl IdListIds {
    pub(super) fn build_image(
        &self,
        name: &str,
        keys: (Vec<[u8; 8]>, Vec<&str>),
    ) -> Option<IdListImage> {
        if self.key_width() == Width::Bits48 {
            return IdListImage::build_heap(&[0; 32], name, keys).ok();
        }
        // Leave arbitrary strings from public insertions in the existing set.
        if !keys.0.is_empty() {
            return None;
        }
        from_keys(self.key_width(), keys.1.len(), keys.1.into_iter())
    }

    pub(super) fn replay_initial(&self, name: &str, body: &str) -> Option<Self> {
        // Each file width fixes the unpadded Base64 length. A reference to an
        // array costs one pointer per entry in the temporary replay table.
        match self.key_width() {
            Width::Bits48 => self.replay_general(name, body),
            Width::Bits64 => self.replay_fixed::<11>(name, body),
            Width::Bits128 => self.replay_fixed::<22>(name, body),
            Width::Bits144 => self.replay_fixed::<24>(name, body),
        }
    }

    fn replay_general(&self, name: &str, body: &str) -> Option<Self> {
        let mut ids = OwnedIds::<&str>::default();
        ids.replay(edits(body));
        if ids.inline.is_empty() && ids.other.is_empty() {
            return Some(self.with_storage(Default::default()));
        }
        let keys = (
            ids.inline.into_iter().map(|key| key.0).collect(),
            ids.other.into_iter().collect(),
        );
        self.build_image(name, keys)
            .map(|image| self.repacked(image))
    }

    fn replay_fixed<const ENCODED_LEN: usize>(&self, name: &str, body: &str) -> Option<Self> {
        let mut live = AHashSet::<&[u8; ENCODED_LEN]>::new();
        for (key, add) in edits(body) {
            let Ok(key) = key.as_bytes().try_into() else {
                drop(live);
                return self.replay_general(name, body);
            };
            if add {
                live.insert(key);
            } else {
                live.remove(key);
            }
        }
        if live.is_empty() {
            return Some(self.with_storage(Default::default()));
        }
        // Transfer ownership so the table is freed after decoding the ranks,
        // before the packer allocates the final image.
        from_keys(self.key_width(), live.len(), live.into_iter()).map(|image| self.repacked(image))
    }

    pub(super) fn image_from_adds<'a>(
        &self,
        name: &str,
        body: Cow<'a, str>,
    ) -> Result<IdListImage, Cow<'a, str>> {
        if self.key_width() == Width::Bits48 {
            return IdListImage::try_heap_from_adds(&[0; 32], name, body);
        }
        // Size the sort buffer once and skip the string table on a fresh snapshot.
        let image = edits(&body)
            .try_fold(0, |n, (_, add)| add.then_some(n + 1))
            .and_then(|n| from_keys(self.key_width(), n, edits(&body).map(|(key, _)| key)));
        image.ok_or(body)
    }

    /// At the scratch limit, numeric images still take the ordinary materialization
    /// path. At batch end they can be repacked under the list's snapshot identity.
    pub(super) fn merged_image(&self, name: Option<&str>) -> Option<IdListImage> {
        let Storage::Pending(pending) = &self.storage else {
            return None;
        };
        let width = self.key_width();
        if pending.base.key_bytes() != Some(width.bytes()) {
            return None;
        }
        if width == Width::Bits48 {
            if !pending.changes.other.is_empty() {
                return None;
            }
            return pending.base.try_merge_heap(
                name?,
                pending.counts.0,
                pending
                    .changes
                    .inline
                    .iter()
                    .map(|(key, &present)| (&key.0, present)),
            );
        }
        let mut edits = Vec::with_capacity(pending.changes.len());
        for (key, present) in pending.changes.iter() {
            edits.push((decode_key(width.bytes(), key)?, present));
        }
        edits.sort_unstable();
        let keys = merge_edits(pending.base.packed_keys(), edits.into_iter());
        IdListImage::from_sorted(width, pending.counts.1, keys).ok()
    }
}
