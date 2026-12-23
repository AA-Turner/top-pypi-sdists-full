//! File identity applies to the whole append log. Byte offsets include the header.
use super::IdListIds;
use crate::elias_fano::packed::MAX_KEY_BYTES;
use crate::hashing::{IdListFingerprintWidth as Width, with_id_list_fingerprint};
use crate::id_list_snapshot::{self, RECORD_BYTES};
use base64::{Engine, prelude::BASE64_STANDARD_NO_PAD};
use std::{borrow::Cow, io};

pub(crate) const FILE_PREFIX: &str = "idlist-v2.";
const HEADER: &[u8] = b"!statsig-id-list-v2 ";

/// How a versioned ID-list file represents each key.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
#[non_exhaustive]
pub enum IdListKeyFormat {
    /// SHA-256 of the whole ID, truncated to the given width.
    Digest(Width),
    /// The 24 alphanumeric characters after the case-sensitive `user-` prefix.
    ExactUserId,
}

use IdListKeyFormat::{Digest, ExactUserId};

impl IdListKeyFormat {
    /// Versioned copy of the legacy signed records.
    pub const SHA256_48: Self = Digest(Width::Bits48);

    /// Parse the encoding token from a manifest or file.
    pub fn parse(token: &str) -> Option<Self> {
        if token == ExactUserId.token() {
            return Some(ExactUserId);
        }
        Width::ALL
            .iter()
            .copied()
            .find(|w| w.digest_token() == token)
            .map(Digest)
    }

    /// Encoding token in the manifest, file ID and header.
    pub const fn token(self) -> &'static str {
        match self {
            Digest(w) => w.digest_token(),
            ExactUserId => "user-id-144",
        }
    }

    /// Whether the file stores recoverable IDs.
    pub const fn is_exact(self) -> bool {
        matches!(self, ExactUserId)
    }

    /// Physical width of the decoded key, regardless of how the ID was encoded.
    pub const fn width(self) -> Width {
        match self {
            Digest(w) => w,
            ExactUserId => Width::Bits144,
        }
    }

    /// ASCII bytes in a key, excluding the edit sign and trailing newline.
    pub const fn key_len(self) -> usize {
        (self.width() as usize).div_ceil(6)
    }

    /// Byte offset of the first signed record.
    pub const fn header_len(self) -> usize {
        HEADER.len() + self.token().len() + 1
    }

    /// Return the records only if the complete header matches this format.
    pub fn strip_header(self, file: &[u8]) -> Option<&[u8]> {
        file.strip_prefix(HEADER)?
            .strip_prefix(self.token().as_bytes())?
            .strip_prefix(b"\n")
    }

    fn valid_key(self, key: &str) -> bool {
        match self {
            Digest(w) => {
                BASE64_STANDARD_NO_PAD.decode_slice(key, &mut [0; MAX_KEY_BYTES]) == Ok(w.bytes())
            }
            ExactUserId => {
                key.len() == self.key_len() && key.as_bytes().iter().all(u8::is_ascii_alphanumeric)
            }
        }
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub(crate) enum KeyEncoding {
    Legacy,
    Versioned(IdListKeyFormat),
    Unsupported,
}

use KeyEncoding::{Legacy, Unsupported, Versioned};

impl KeyEncoding {
    pub(crate) fn for_file(file_id: Option<&str>) -> Self {
        let Some(id) = file_id.and_then(|id| id.strip_prefix(FILE_PREFIX)) else {
            return Legacy;
        };
        id.split_once('.')
            .filter(|(_, source)| !source.is_empty())
            .and_then(|(token, _)| IdListKeyFormat::parse(token))
            .map_or(Unsupported, Versioned)
    }

    pub(super) fn key_width(self) -> Option<Width> {
        match self {
            Legacy => Some(Width::Bits48),
            Versioned(format) => Some(format.width()),
            Unsupported => None,
        }
    }

    /// The 48-bit bulk builder accepts headerless records and reuses owned buffers.
    pub(super) fn ef_records(self, mut body: Cow<'_, str>) -> Cow<'_, str> {
        let format = IdListKeyFormat::SHA256_48;
        if self == Versioned(format) && format.strip_header(body.as_bytes()).is_some() {
            match &mut body {
                Cow::Borrowed(s) => *s = &s[format.header_len()..],
                Cow::Owned(s) => {
                    s.drain(..format.header_len());
                }
            }
        }
        body
    }

    pub(crate) fn valid_size(self, size: u64) -> bool {
        let Versioned(format) = self else {
            return false;
        };
        size.checked_sub(format.header_len() as u64)
            .is_some_and(|n| n % (format.key_len() as u64 + 2) == 0)
    }

    pub(super) fn validate(self, start: u64, changes: &str) -> io::Result<()> {
        let invalid = io::ErrorKind::InvalidData;
        let format = match self {
            Legacy => return Ok(()),
            Unsupported => return Err(invalid.into()),
            Versioned(format) => format,
        };
        let records = if start == 0 {
            format.strip_header(changes.as_bytes()).ok_or(invalid)?;
            &changes[format.header_len()..]
        } else if self.valid_size(start) {
            changes
        } else {
            return Err(invalid.into());
        };
        if format == IdListKeyFormat::SHA256_48 {
            let (rows, tail) = records.as_bytes().as_chunks::<RECORD_BYTES>();
            let valid = tail.is_empty()
                && rows.iter().all(|row| match row {
                    [b'+' | b'-', key @ .., b'\n'] => id_list_snapshot::decode(key).is_some(),
                    _ => false,
                });
            return valid.then_some(()).ok_or_else(|| invalid.into());
        }
        for line in records.split_inclusive('\n') {
            let key = line
                .strip_suffix('\n')
                .and_then(|s| s.strip_prefix(['+', '-']))
                .ok_or(invalid)?;
            if !format.valid_key(key) {
                return Err(invalid.into());
            }
        }
        Ok(())
    }

    pub(crate) fn matches(self, id: &str, contains: impl FnOnce(&str) -> bool) -> bool {
        let width = match self {
            Legacy => Width::Bits48,
            Versioned(Digest(width)) => width,
            Versioned(ExactUserId) => {
                return id
                    .strip_prefix("user-")
                    .filter(|key| ExactUserId.valid_key(key))
                    .is_some_and(contains);
            }
            Unsupported => return false,
        };
        with_id_list_fingerprint(id, width, contains)
    }

    /// Choose the probe when building a resident membership from verified edits.
    pub(super) fn bind(self) -> fn(&IdListIds, &str) -> bool {
        use Width::*;
        #[inline(always)]
        fn probe(ids: &IdListIds, id: &str, width: Width) -> bool {
            with_id_list_fingerprint(id, width, |key| ids.contains(key))
        }
        match self {
            Legacy | Versioned(Digest(Bits48)) => |ids, id| probe(ids, id, Bits48),
            Versioned(Digest(Bits64)) => |ids, id| probe(ids, id, Bits64),
            Versioned(Digest(Bits128)) => |ids, id| probe(ids, id, Bits128),
            Versioned(Digest(Bits144)) => |ids, id| probe(ids, id, Bits144),
            Versioned(ExactUserId) => |ids, id| {
                id.strip_prefix("user-")
                    .filter(|key| key.len() == ExactUserId.key_len())
                    .is_some_and(|key| ids.contains(key))
            },
            Unsupported => |_, _| false,
        }
    }
}
