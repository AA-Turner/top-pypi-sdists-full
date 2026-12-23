use super::{IdListIds, KeyEncoding, PendingDelta, Storage, Width};
use crate::IdListKeyFormat;

impl IdListIds {
    pub(in crate::id_lists_adapter) fn with_key_width(width: Width) -> Self {
        Self::for_encoding(KeyEncoding::Versioned(IdListKeyFormat::Digest(width)))
    }

    pub(in crate::id_lists_adapter) fn has_compact_base(&self) -> bool {
        self.base_image().is_some_and(|image| image.is_compact())
    }

    pub(in crate::id_lists_adapter) fn assert_packed_width(&self, expected: Option<Width>) {
        let packed = self.base_image().and_then(|image| {
            let width = image.key_bytes()?;
            assert!(!image.has_cached_iter_keys(), "keys were expanded");
            Some(width)
        });
        assert_eq!(packed, expected.map(Width::bytes));
    }

    pub(in crate::id_lists_adapter) fn pending(&self) -> Option<&PendingDelta> {
        if let Storage::Pending(p) = &self.storage {
            Some(p)
        } else {
            None
        }
    }

    pub(in crate::id_lists_adapter) fn base_digest(&self) -> Option<[u8; 32]> {
        self.base_image()
            .filter(|image| image.is_mapped())
            .map(|image| image.content_digest())
    }

    pub(crate) fn owned_capacities_for_test(&self) -> Option<(usize, usize)> {
        if let Storage::Owned(ids) = &self.storage {
            Some((ids.inline.capacity(), ids.other.capacity()))
        } else {
            None
        }
    }

    pub(in crate::id_lists_adapter) fn delta_len_for_test(&self) -> usize {
        match &self.storage {
            Storage::Pending(p) => p.changes.len(),
            _ => 0,
        }
    }
}
