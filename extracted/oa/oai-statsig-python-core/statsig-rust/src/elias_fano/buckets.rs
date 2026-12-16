use super::{BuildError, packed, sort};

// The final offset ends the last bucket.
pub(super) struct Buckets<T = u32> {
    offsets: Vec<usize>,
    lows: Vec<T>,
}

// The upper 16 bits select the bucket, leaving four bytes per addition.
impl Buckets {
    pub(super) const INDEX_BYTES: usize = ((1 << 16) + 1) * size_of::<usize>();

    pub(super) fn narrow(
        ranks: impl Iterator<Item = u64> + Clone,
        min_count: usize,
        capacity: usize,
    ) -> Result<(usize, Self), BuildError> {
        let (count, offsets) = histogram::<32>(ranks.clone(), min_count)?;
        if count > capacity {
            return Err(BuildError::ScratchBudgetExceeded);
        }
        let mut buckets = scatter::<32, _>(ranks, offsets, |x| x as u32);
        for bounds in buckets.offsets.windows(2) {
            buckets.lows[bounds[0]..bounds[1]].sort_unstable();
        }
        Ok((count, buckets))
    }

    pub(super) fn unique(&self) -> impl Iterator<Item = u64> + '_ {
        self.offsets
            .windows(2)
            .enumerate()
            .flat_map(|(high, bounds)| {
                self.lows[bounds[0]..bounds[1]]
                    .chunk_by(|a, b| a == b)
                    .map(move |group| ((high as u64) << 32) | u64::from(group[0]))
            })
    }
}

// Ten high bits keep the first scatter local to 1,024 write positions.
// The remaining 38 bits fit in five bytes. Expand only one bin at a time.
pub(super) type Partitioned = Buckets<[u8; 5]>;
const LOW_BITS: usize = packed::RANK_BITS - 10;

fn low_word(x: u64) -> [u8; 5] {
    // Two bits overlap the high digit. They are constant within a bin.
    x.to_le_bytes()[..5].try_into().unwrap()
}

fn expand([a, b, c, d, e]: [u8; 5]) -> u64 {
    u64::from_le_bytes([a, b, c, d, e, 0, 0, 0])
}

impl Partitioned {
    pub(super) fn count(&self) -> usize {
        self.lows.len()
    }

    pub(super) fn prepare(
        ranks: impl Iterator<Item = u64> + Clone,
        upper: usize,
        budget: usize,
        min_count: usize,
    ) -> Result<Option<(usize, Self)>, BuildError> {
        const SMALL: usize = 1 << 21;
        let budget = budget.saturating_sub(((1 << 10) + 1) * size_of::<usize>());
        if upper <= SMALL || upper > budget / 5 || ranks.clone().take(64).is_sorted() {
            return Ok(None);
        }
        let (count, counts) = histogram::<LOW_BITS>(ranks.clone(), min_count)?;
        let largest = *counts.iter().max().unwrap();
        if count <= SMALL || largest > (budget - 5 * count) / 16 || largest > u32::MAX as usize {
            return Ok(None);
        }
        let mut bins = scatter::<LOW_BITS, _>(ranks, counts, low_word);
        let mut words = Vec::with_capacity(largest);
        let mut scratch = Vec::with_capacity(largest);
        let mut out = 0;
        for i in 0..bins.offsets.len() - 1 {
            let group = &bins.lows[bins.offsets[i]..bins.offsets[i + 1]];
            words.clear();
            words.extend(group.iter().map(|&low| expand(low).to_ne_bytes()));
            sort::sort_bucket(&mut words, &mut scratch, LOW_BITS);
            // Compact behind the unread bins and retain only distinct ranks.
            bins.offsets[i] = out;
            for word in &words {
                bins.lows[out] = low_word(u64::from_ne_bytes(*word));
                out += 1;
            }
        }
        *bins.offsets.last_mut().unwrap() = out;
        bins.lows.truncate(out);
        Ok(Some((count, bins)))
    }

    pub(super) fn unique(&self) -> impl Iterator<Item = u64> + '_ {
        self.offsets
            .windows(2)
            .enumerate()
            .flat_map(|(high, bounds)| {
                self.lows[bounds[0]..bounds[1]]
                    .iter()
                    .map(move |&low| ((high as u64) << LOW_BITS) | expand(low))
            })
    }
}

fn histogram<const SHIFT: usize>(
    ranks: impl Iterator<Item = u64>,
    min_count: usize,
) -> Result<(usize, Vec<usize>), BuildError> {
    let mut counts = vec![0; (1 << (packed::RANK_BITS - SHIFT)) + 1];
    for rank in ranks {
        counts[(rank >> SHIFT) as usize] += 1;
    }
    let count = counts.iter().sum();
    if count < min_count {
        return Err(BuildError::TooFewRanks);
    }
    Ok((count, counts))
}

fn scatter<const SHIFT: usize, T: Copy + Default>(
    ranks: impl Iterator<Item = u64>,
    mut offsets: Vec<usize>,
    low: impl Fn(u64) -> T,
) -> Buckets<T> {
    let mut count = 0;
    for offset in &mut offsets {
        count += *offset;
        *offset = count;
    }
    // Filling backwards turns exclusive ends into bucket starts.
    let mut lows = vec![T::default(); count];
    for rank in ranks {
        let offset = &mut offsets[(rank >> SHIFT) as usize];
        *offset -= 1;
        lows[*offset] = low(rank);
    }
    Buckets { offsets, lows }
}
