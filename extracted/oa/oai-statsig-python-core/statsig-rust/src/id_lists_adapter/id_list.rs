use super::PreparedIdListUpdate;
use super::file_format::{FILE_PREFIX, KeyEncoding};
use super::id_list_ids::CompactionPolicy;
use serde::Serialize;

use crate::{
    id_lists_adapter::{IdListIds, IdListMetadata, IdListUpdate},
    unwrap_or_noop,
};
use std::{borrow::Cow, io, sync::Arc};

#[derive(Clone, Serialize)]
pub struct IdList {
    pub metadata: IdListMetadata,

    #[serde(skip_serializing)]
    pub ids: Arc<IdListIds>,
}

/// The generation and byte length of an ordinary ID-list file. A signed URL may
/// change while these values and the installed membership stay the same.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct IdListFileVersion<'a> {
    pub file_id: Option<&'a str>,
    /// Compares signed SDK and unsigned proxy manifest timestamps without narrowing either.
    pub creation_time: i128,
    pub size: u64,
}

impl IdListMetadata {
    pub(crate) fn key_encoding(&self) -> KeyEncoding {
        KeyEncoding::for_file(self.file_id.as_deref())
    }

    pub(crate) fn is_encoded_file(&self) -> bool {
        self.file_id
            .as_deref()
            .is_some_and(|s| s.starts_with(FILE_PREFIX))
    }

    pub(crate) fn file_version(&self) -> IdListFileVersion<'_> {
        IdListFileVersion {
            file_id: self.file_id.as_deref(),
            creation_time: self.creation_time.into(),
            size: self.size,
        }
    }
}

impl IdListFileVersion<'_> {
    /// Compute the v1 membership revision for this prefix of an ID-list file.
    /// The SDK uses the advertised size, and the proxy uses the size it indexed.
    /// SHA-256 covers `statsig-id-list-v1`, the big-endian u64 creation time and size,
    /// and the UTF-8 file ID, in that order. An unidentified file has no revision.
    pub fn membership_revision(self) -> Option<[u8; 32]> {
        use sha2::{Digest, Sha256};

        let file_id = self.file_id.filter(|id| !id.is_empty())?;
        let created = u64::try_from(self.creation_time).ok()?;
        let digest = Sha256::new()
            .chain_update(b"statsig-id-list-v1")
            .chain_update(created.to_be_bytes())
            .chain_update(self.size.to_be_bytes())
            .chain_update(file_id.as_bytes())
            .finalize();
        Some(digest.into())
    }

    fn is_older_than(&self, previous: IdListFileVersion<'_>) -> bool {
        self.creation_time < previous.creation_time
    }

    fn requires_full_replay(&self, previous: IdListFileVersion<'_>) -> bool {
        self.creation_time > previous.creation_time || self.file_id != previous.file_id
    }

    // The HTTP adapter selects bytes before its update listener decides whether
    // to install them. Keep that download contract for custom listeners.
    pub(super) fn download_from(
        &self,
        previous: Option<IdListFileVersion<'_>>,
    ) -> Option<IdListFileUpdate> {
        let start = match previous {
            None => 0,
            Some(old) if self.requires_full_replay(old) => 0,
            Some(old) if old.size < self.size => old.size,
            Some(_) => return None,
        };
        Some(IdListFileUpdate {
            start,
            end: self.size,
            encoding: KeyEncoding::for_file(self.file_id),
        })
    }

    /// Plan a full replay or an append from the installed cursor. An older file,
    /// an unchanged file, or a same-file shrink has no update to apply.
    pub fn update_from(&self, previous: Option<IdListFileVersion<'_>>) -> Option<IdListFileUpdate> {
        if previous.is_some_and(|old| self.is_older_than(old)) {
            return None;
        }
        self.download_from(previous)
    }
}

/// The byte range to consume from a complete ordinary ID-list file.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct IdListFileUpdate {
    pub(super) start: u64,
    end: u64,
    encoding: KeyEncoding,
}

impl IdListFileUpdate {
    /// Build a new membership snapshot from a body starting at byte zero. For
    /// an append, supply the membership used to plan this update. Extra bytes
    /// past the target size are left for a future update. Versioned replays
    /// verify the header against the file ID. Appends require an installed
    /// file prefix of the expected length and encoding.
    pub fn apply_to_membership(
        &self,
        name: &str,
        previous: Option<&IdListMembership>,
        body: &[u8],
    ) -> io::Result<IdListMembership> {
        if (body.len() as u64) < self.end {
            return Err(io::ErrorKind::UnexpectedEof.into());
        }
        let mut members = if self.start == 0 {
            IdListMembership::empty(self.encoding)
        } else {
            if let KeyEncoding::Versioned(format) = self.encoding {
                format
                    .strip_header(&body[..self.end as usize])
                    .ok_or(io::ErrorKind::InvalidData)?;
            }
            previous
                .filter(|old| {
                    old.ids.encoding() == self.encoding
                        && (self.encoding == KeyEncoding::Legacy || old.cursor == self.start)
                })
                .cloned()
                .ok_or_else(|| {
                    io::Error::new(
                        io::ErrorKind::InvalidInput,
                        "missing or incompatible membership for ID-list append",
                    )
                })?
        };
        // Both offsets fit in usize because start <= end <= body.len().
        members.apply(name, &body[self.start as usize..self.end as usize])?;
        Ok(members)
    }
}

/// A resident ID list using the SDK's private Elias–Fano update policy.
/// Clones share their current contents and can subsequently be updated independently.
#[derive(Clone)]
pub struct IdListMembership {
    ids: Arc<IdListIds>,
    cursor: u64,
    probe: fn(&IdListIds, &str) -> bool,
}

impl Default for IdListMembership {
    fn default() -> Self {
        Self::empty(KeyEncoding::Legacy)
    }
}

impl IdListMembership {
    fn empty(encoding: KeyEncoding) -> Self {
        Self {
            ids: Arc::new(IdListIds::for_encoding(encoding)),
            cursor: 0,
            probe: encoding.bind(),
        }
    }

    /// Apply a complete signed changeset for this list. Start with an empty instance
    /// for a replacement file and pass only the new records when appending.
    /// Pass a `Vec<u8>` to let the initial index build reuse its allocation.
    /// Appends can be read directly from a borrowed `&[u8]`.
    /// A default instance uses the legacy format and skips unrecognized lines.
    /// To establish an encoded file's encoding, use [IdListFileUpdate::apply_to_membership].
    /// Subsequent edits must be complete records in that encoding.
    /// Invalid UTF-8 rejects the entire changeset before any edits are applied.
    pub fn apply<'a>(&mut self, name: &str, changeset: impl Into<Cow<'a, [u8]>>) -> io::Result<()> {
        let body = match changeset.into() {
            Cow::Borrowed(bytes) => {
                Cow::Borrowed(std::str::from_utf8(bytes).map_err(|_| io::ErrorKind::InvalidData)?)
            }
            Cow::Owned(bytes) => {
                Cow::Owned(String::from_utf8(bytes).map_err(|_| io::ErrorKind::InvalidData)?)
            }
        };
        let encoding = self.ids.encoding();
        if encoding != KeyEncoding::Legacy {
            encoding.validate(self.cursor, &body)?;
            self.cursor = self
                .cursor
                .checked_add(body.len() as u64)
                .ok_or(io::ErrorKind::InvalidData)?;
        }
        self.ids
            .apply_changeset(name, body, IdListEncoding::EliasFano);
        Ok(())
    }

    /// Check an encoded file key (the text after the sign on a membership record).
    pub fn contains(&self, key: &str) -> bool {
        self.ids.contains(key)
    }

    /// Check the original ID using the comparison chosen when the file was loaded.
    #[inline]
    pub fn contains_id(&self, id: &str) -> bool {
        (self.probe)(&self.ids, id)
    }
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) enum IdListEncoding {
    Hash,
    EliasFano,
}

impl IdListEncoding {
    pub(crate) fn from_options(options: Option<&crate::StatsigOptions>) -> Self {
        match options.and_then(|options| options.enable_id_list_elias_fano) {
            Some(false) => Self::Hash,
            _ => Self::EliasFano,
        }
    }
}

impl IdList {
    #[inline]
    pub(crate) fn contains_value(&self, id: &str) -> bool {
        self.ids
            .encoding()
            .matches(id, |key| self.ids.contains(key))
    }

    pub(crate) fn select_base<'a>(
        installed: Option<&'a IdList>,
        snapshot: Option<&'a IdList>,
    ) -> Option<&'a IdList> {
        snapshot
            .filter(|base| {
                installed
                    .is_none_or(|old| old.metadata.creation_time <= base.metadata.creation_time)
            })
            .or(installed)
    }

    pub(crate) fn build(
        previous: Option<&Self>,
        update: PreparedIdListUpdate,
        encoding: IdListEncoding,
    ) -> Self {
        match update {
            PreparedIdListUpdate::Base(list) => {
                if let Some(old) =
                    previous.filter(|old| old.metadata.creation_time > list.metadata.creation_time)
                {
                    return old.clone();
                }
                list
            }
            PreparedIdListUpdate::Raw(update) => {
                let mut list = previous
                    .cloned()
                    .unwrap_or_else(|| Self::new(update.new_metadata.clone()));
                list.apply_update_with_encoding(encoding, update);
                list
            }
        }
    }

    pub(crate) fn same_membership(&self, other: &Self) -> bool {
        self.metadata.file_version() == other.metadata.file_version()
            && Arc::ptr_eq(&self.ids, &other.ids)
    }

    /// Start an empty list in the encoding declared by the selected file ID.
    pub fn new(mut metadata: IdListMetadata) -> Self {
        metadata.size = 0;
        Self {
            ids: Arc::new(IdListIds::for_encoding(metadata.key_encoding())),
            metadata,
        }
    }

    pub fn apply_update(&mut self, update: IdListUpdate) {
        self.apply_update_with_encoding(IdListEncoding::Hash, update);
    }

    pub(crate) fn apply_update_with_encoding(
        &mut self,
        encoding: IdListEncoding,
        update: IdListUpdate,
    ) {
        let changeset_data = unwrap_or_noop!(update.raw_changeset);
        let consumed = changeset_data.len() as u64;
        let updated_meta = update.new_metadata;
        // A listener may supply a partial HTTP response or a delta with no
        // advertised size. Advance by its actual bytes after checking the generation.
        let current = self.metadata.file_version();
        let target = updated_meta.file_version();
        if target.is_older_than(current) {
            return;
        }
        if target.requires_full_replay(current) {
            *self = Self::new(updated_meta);
        }

        self.ids
            .apply_changeset(&self.metadata.name, changeset_data.into(), encoding);
        self.metadata.size += consumed;
    }
}

impl IdListIds {
    fn apply_changeset(
        self: &mut Arc<Self>,
        name: &str,
        changeset: Cow<'_, str>,
        encoding: IdListEncoding,
    ) {
        match encoding {
            IdListEncoding::Hash => self.apply_edits(&changeset, CompactionPolicy::Immediate),
            IdListEncoding::EliasFano => {
                self.apply_private_elias_fano_changes(name, self.encoding().ef_records(changeset))
            }
        }
    }

    fn apply_private_elias_fano_changes(
        self: &mut Arc<Self>,
        name: &str,
        changeset_data: Cow<'_, str>,
    ) {
        if changeset_data.is_empty() {
            return;
        }
        let Err(changeset_data) = self.try_initial_image(name, changeset_data) else {
            return;
        };

        self.apply_edits(&changeset_data, CompactionPolicy::Batch);
        self.finish_private_batch(name);
    }

    fn apply_edits(self: &mut Arc<Self>, changeset: &str, policy: CompactionPolicy) {
        let mut edits = edits(changeset);
        // Delay copy-on-write until an edit changes membership.
        let Some(first_change) = edits.find(|(id, present)| self.contains(id) != *present) else {
            return;
        };
        let ids = Arc::make_mut(self);
        ids.replay(std::iter::once(first_change).chain(edits), policy);
    }
}

// Eight-byte IDs dominate raw replay. Check a whole LF-terminated record
// at once, falling back to ordinary line splitting for all other lengths.
pub(super) fn edits(mut body: &str) -> impl Iterator<Item = (&str, bool)> {
    std::iter::from_fn(move || {
        loop {
            if body.is_empty() {
                return None;
            }
            if let Some([sign @ (b'+' | b'-'), key @ .., b'\n']) =
                body.as_bytes().first_chunk::<10>()
            {
                if key[0].is_ascii_graphic() && key[7] != b'\r' && !key.contains(&b'\n') {
                    let edit = (&body[1..9], *sign == b'+');
                    body = &body[10..];
                    return Some(edit);
                }
            }
            let Some((line, rest)) = body.split_once('\n') else {
                // A final CR without LF belongs to the key, as in str::lines.
                return parse_edit(std::mem::take(&mut body));
            };
            body = rest;
            if let Some(edit) = parse_edit(line.strip_suffix('\r').unwrap_or(line)) {
                return Some(edit);
            }
        }
    })
}

pub(super) fn is_complete_record_prefix(changeset: &str) -> bool {
    changeset.ends_with('\n') && changeset.lines().all(|line| parse_edit(line).is_some())
}

#[inline]
fn parse_edit(change: &str) -> Option<(&str, bool)> {
    let (sign, id) = change.split_at_checked(1)?;
    let present = match sign {
        "+" => true,
        "-" => false,
        _ => return None,
    };
    (!id.trim_start().is_empty()).then_some((id, present))
}

#[cfg(test)]
#[path = "__tests__/id_list_tests.rs"]
mod tests;
