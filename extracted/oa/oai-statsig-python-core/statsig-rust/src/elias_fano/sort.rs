use super::packed::RANK_BITS;

const DIGIT_BITS: usize = 10;
const BINS: usize = 1 << DIGIT_BITS;

fn rank(word: &[u8; 8]) -> u64 {
    u64::from_ne_bytes(*word)
}

pub(super) fn sort_unique(ranks: &mut Vec<[u8; 8]>, budget: usize) {
    // Count spare capacity and duplicates against the heap budget.
    if ranks.len() < BINS / 2
        || ranks.capacity() + ranks.len() > budget / 8
        || ranks.len() > u32::MAX as usize
    {
        ranks.sort_unstable_by_key(rank);
    } else if !ranks.is_sorted_by_key(rank) {
        let mut scratch = vec![[0; 8]; ranks.len()];
        // A second pass pays off for large bins and writes back into ranks.
        let subdivide = ranks.len() > BINS * 32;
        let has_small_bins =
            partition::<BINS>(ranks, &mut scratch, RANK_BITS - DIGIT_BITS, subdivide);
        if !subdivide {
            *ranks = scratch;
        }
        if has_small_bins {
            finish_small_bins(ranks);
            return;
        }
    }
    ranks.dedup();
}

// The high digit is already fixed. Subdivide once, reusing two buffers
// sized to the largest coarse bucket instead of the entire input.
pub(super) fn sort_bucket(
    words: &mut Vec<[u8; 8]>,
    scratch: &mut Vec<[u8; 8]>,
    remaining_bits: usize,
) {
    const BITS: usize = 12;
    if words.len() < (1 << BITS) / 4 {
        words.sort_unstable_by_key(rank);
    } else {
        scratch.resize(words.len(), [0; 8]);
        let small = partition::<{ 1 << BITS }>(words, scratch, remaining_bits - BITS, false);
        std::mem::swap(words, scratch);
        if small {
            finish_small_bins(words);
            return;
        }
    }
    words.dedup();
}

// Group ranks by a high digit so every rank in one bin precedes the next bin.
// A single pass leaves the result in dest. Two passes leave it in src.
// Return true if any two- or three-member bins still need sorting.
fn partition<const BINS: usize>(
    src: &mut [[u8; 8]],
    dest: &mut [[u8; 8]],
    shift: usize,
    subdivide: bool,
) -> bool {
    let bin = |word: &[u8; 8]| (rank(word) >> shift) as usize & (BINS - 1);
    let mut offsets = [0u32; BINS];
    for word in src.iter() {
        offsets[bin(word)] += 1;
    }
    // Convert counts to starting offsets. Placing each rank advances its
    // bin's offset, leaving the exclusive end of each bin in the same array.
    let mut start = 0;
    for offset in &mut offsets {
        let count = *offset;
        *offset = start;
        start += count;
    }
    for word in src.iter() {
        let offset = &mut offsets[bin(word)];
        dest[*offset as usize] = *word;
        *offset += 1;
    }

    let mut start = 0;
    let mut has_small_bins = false;
    for &end in &offsets {
        let end = end as usize;
        let group = &mut dest[start..end];
        if !subdivide {
            if group.len() > 3 {
                group.sort_unstable_by_key(rank);
            } else {
                has_small_bins |= group.len() > 1;
            }
        } else if group.len() < BINS / 4 {
            // Avoid another 1,024-bin histogram for sparsely populated bins.
            src[start..end].copy_from_slice(group);
            src[start..end].sort_unstable_by_key(rank);
        } else {
            has_small_bins |= partition::<BINS>(
                group,
                &mut src[start..end],
                shift - BINS.ilog2() as usize,
                false,
            );
        }
        start = end;
    }
    has_small_bins
}

// Only bins of up to three ranks can be unsorted, so no rank can move
// more than two positions to the left. Keep the two largest seen so far
// and emit the smallest of those two and the next input. Compact in place.
fn finish_small_bins(ranks: &mut Vec<[u8; 8]>) {
    let mut lower = rank(&ranks[0]).min(rank(&ranks[1]));
    let mut upper = rank(&ranks[0]).max(rank(&ranks[1]));
    let mut previous = u64::MAX; // Outside the 48-bit rank space.
    let mut out = 0;
    for i in 2..ranks.len() {
        let next = rank(&ranks[i]);
        let smallest = lower.min(next);
        lower = lower.max(next).min(upper);
        upper = upper.max(next);
        ranks[out] = smallest.to_ne_bytes();
        out += usize::from(smallest != previous);
        previous = smallest;
    }
    ranks.truncate(out);
    if lower != previous {
        ranks.push(lower.to_ne_bytes());
    }
    if upper != lower {
        ranks.push(upper.to_ne_bytes());
    }
}
