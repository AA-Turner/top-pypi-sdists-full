//! Build an exact set from a replayable stream of 48-bit ranks.
use super::{buckets::Buckets, packed::Ef, sort};

#[derive(Debug, PartialEq, Eq)]
pub(crate) enum BuildError {
    TooFewRanks,
    ScratchBudgetExceeded,
    UnsupportedCount,
    TooDense,
}

pub(crate) struct Builder {
    scratch: usize,
}

impl Builder {
    pub(crate) fn narrow_bytes(count: usize) -> usize {
        count
            .saturating_mul(size_of::<u32>())
            .saturating_add(Buckets::INDEX_BYTES)
    }

    /// Maximum heap bytes for ranks, bucket offsets and sorting buffers.
    pub(crate) fn new(scratch: usize) -> Self {
        Self { scratch }
    }

    /// Clones must yield the same ranks in the same order.
    /// Check the minimum before sorting, counting duplicate inputs.
    pub(crate) fn prepare(
        &self,
        ranks: impl Iterator<Item = u64> + Clone,
        min_count: usize,
    ) -> Result<PreparedSet, BuildError> {
        let min_count = min_count.max(1);
        let upper = ranks.size_hint().1.unwrap_or(usize::MAX);
        if let Some((count, bins)) =
            super::buckets::Partitioned::prepare(ranks.clone(), upper, self.scratch, min_count)?
        {
            return PreparedSet::bucketed(count, bins.count(), Members::Partitioned(bins));
        }
        let capacity = self.scratch / size_of::<u64>();
        // Narrow ranks only save space when the directory fits in the savings.
        let narrow_capacity = self.scratch.saturating_sub(Buckets::INDEX_BYTES) / size_of::<u32>();
        if upper > capacity && narrow_capacity > capacity {
            let (count, bins) = Buckets::narrow(ranks, min_count, narrow_capacity)?;
            return PreparedSet::bucketed(count, bins.unique().count(), Members::Narrow(bins));
        }
        // A prefix can stop well before the iterator's upper bound.
        let mut words = Vec::new();
        for rank in ranks {
            debug_assert!(rank < 1 << 48);
            if words.len() == words.capacity() {
                let remaining = capacity - words.len();
                if remaining == 0 {
                    return Err(BuildError::ScratchBudgetExceeded);
                }
                words.reserve_exact(remaining.min(words.len().max(4)));
            }
            words.push(rank.to_ne_bytes());
        }
        let input_count = words.len();
        if input_count < min_count {
            return Err(BuildError::TooFewRanks);
        }
        sort::sort_unique(&mut words, self.scratch);
        if !Ef::supports_count(words.len()) {
            return Err(BuildError::UnsupportedCount);
        }
        let layout = Ef::for_sorted_ranks(&words)
            .map_err(|_| BuildError::UnsupportedCount)?
            .ok_or(BuildError::TooDense)?;
        Ok(PreparedSet {
            input_count,
            layout,
            members: Members::Words(words),
        })
    }
}

enum Members {
    Words(Vec<[u8; 8]>),
    Narrow(Buckets),
    Partitioned(super::buckets::Partitioned),
}

pub(crate) struct PreparedSet {
    pub(crate) input_count: usize,
    layout: Ef,
    members: Members,
}

impl PreparedSet {
    fn bucketed(input_count: usize, count: usize, members: Members) -> Result<Self, BuildError> {
        let layout =
            Ef::layout(count, super::COUNT_BYTES).map_err(|_| BuildError::UnsupportedCount)?;
        Ok(Self {
            input_count,
            layout,
            members,
        })
    }

    pub(crate) fn encoded_len(&self) -> usize {
        self.layout.end
    }

    /// Write into a zeroed section of exactly `encoded_len()` bytes. Discard the destination on failure.
    pub(crate) fn encode_into_zeroed(self, dst: &mut [u8]) -> Result<(), BuildError> {
        assert_eq!(dst.len(), self.encoded_len());
        match self.members {
            Members::Words(words) => {
                self.layout.pack(&words, dst);
                Ok(())
            }
            Members::Partitioned(bins) => stream(self.layout, dst, bins.unique()),
            Members::Narrow(bins) => stream(self.layout, dst, bins.unique()),
        }
    }
}

fn stream(
    layout: Ef,
    dst: &mut [u8],
    mut ranks: impl Iterator<Item = u64>,
) -> Result<(), BuildError> {
    let mut writer = layout.stream(dst);
    if ranks.all(|rank| writer.push(rank)) && writer.finish() {
        Ok(())
    } else {
        Err(BuildError::TooDense)
    }
}
