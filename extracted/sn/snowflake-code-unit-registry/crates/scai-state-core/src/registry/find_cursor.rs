//! Batched delivery of a `find_all` result.

use std::num::NonZeroUsize;

use crate::generated::types::CodeUnit;

/// The result of a [`super::CodeUnitRegistry::find_all`] query, handed out in
/// batches.
///
/// A binding that copies units across a language boundary pulls one batch at
/// a time, so no single transfer grows with the registry. The match set is
/// computed when the cursor is opened: native memory still holds the whole
/// result until it is drained or dropped.
#[derive(Debug)]
pub struct FindCursor {
    units: std::vec::IntoIter<CodeUnit>,
}

impl FindCursor {
    pub(super) fn new(units: Vec<CodeUnit>) -> Self {
        Self {
            units: units.into_iter(),
        }
    }

    /// Units not yet handed out.
    pub fn remaining(&self) -> usize {
        self.units.len()
    }

    /// Take the next `max` units, or fewer at the end. Empty once exhausted.
    pub fn next_batch(&mut self, max: NonZeroUsize) -> Vec<CodeUnit> {
        self.units.by_ref().take(max.get()).collect()
    }
}
