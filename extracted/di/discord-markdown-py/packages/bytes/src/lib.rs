//! Sets of bytes and scans for them: what the Discord Markdown parser uses to skip over text that
//! cannot begin any syntax.

#![warn(clippy::pedantic)]

use fearless_simd::{Level, dispatch, prelude::*, u8x16};
use memchr::memchr2_iter;

const WORD_BITS: usize = u64::BITS as usize;

/// How many words a [`BitSet`] needs to hold the indices in `0..bits`.
#[must_use]
pub const fn words_for_bits(bits: usize) -> usize {
	bits.div_ceil(WORD_BITS)
}

/// A fixed-size set of indices in `0..WORDS * 64`.
///
/// It is sized in words, not indices, so name one that holds `0..N` as
/// `BitSet<{ words_for_bits(N) }>`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct BitSet<const WORDS: usize> {
	words: [u64; WORDS],
}

impl<const WORDS: usize> BitSet<WORDS> {
	/// An empty set.
	#[must_use]
	pub const fn new() -> Self {
		Self { words: [0; WORDS] }
	}

	const fn word_and_mask(index: usize) -> (usize, u64) {
		(index / WORD_BITS, 1 << (index % WORD_BITS))
	}

	/// Add `index` to the set.
	///
	/// # Panics
	/// If `index` is not below `WORDS * 64`.
	#[inline]
	pub const fn insert(&mut self, index: usize) {
		let (word, mask) = Self::word_and_mask(index);
		self.words[word] |= mask;
	}

	/// Whether `index` is in the set.
	///
	/// # Panics
	/// If `index` is not below `WORDS * 64`.
	#[must_use]
	#[inline]
	pub const fn contains(&self, index: usize) -> bool {
		let (word, mask) = Self::word_and_mask(index);
		self.words[word] & mask != 0
	}

	/// The indices in the set, in ascending order.
	pub fn iter(self) -> impl Iterator<Item = usize> {
		self.words
			.into_iter()
			.enumerate()
			.flat_map(|(word, mut bits)| {
				std::iter::from_fn(move || {
					if bits == 0 {
						return None;
					}
					let bit = bits.trailing_zeros() as usize;
					bits &= bits - 1;
					Some(word * WORD_BITS + bit)
				})
			})
	}
}

impl<const WORDS: usize> Default for BitSet<WORDS> {
	fn default() -> Self {
		Self::new()
	}
}

/// A set of bytes.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct ByteSet(BitSet<{ words_for_bits(256) }>);

impl ByteSet {
	/// The set of no bytes.
	#[must_use]
	pub const fn new() -> Self {
		Self(BitSet::new())
	}

	/// Add `byte` to the set.
	#[inline]
	pub const fn insert(&mut self, byte: u8) {
		self.0.insert(byte as usize);
	}

	/// Add each of `bytes` to the set.
	pub fn extend(&mut self, bytes: impl IntoIterator<Item = u8>) {
		for byte in bytes {
			self.insert(byte);
		}
	}

	/// Whether `byte` is in the set.
	#[must_use]
	#[inline]
	pub const fn contains(&self, byte: u8) -> bool {
		self.0.contains(byte as usize)
	}

	/// The offset of the first of `bytes` that is in the set, or their length if none is.
	#[must_use]
	#[inline]
	pub fn find_in(&self, bytes: &[u8]) -> usize {
		bytes
			.iter()
			.position(|&byte| self.contains(byte))
			.unwrap_or(bytes.len())
	}

	/// The bytes in the set, in ascending order.
	pub fn iter(self) -> impl Iterator<Item = u8> {
		self.0.iter().filter_map(|index| u8::try_from(index).ok())
	}
}

/// How many bytes a [`ByteFinder`] looks at together.
const CHUNK: usize = 16;

/// A [`ByteSet`] readied for [`Self::find_in`], which looks for its first member sixteen bytes at
/// a time where the processor has the instructions to.
///
/// A byte is a row and a column of a 16 by 16 grid: its high and low nibbles. The rows of each
/// half of the grid are given a bit apiece, so that two 16-entry tables per half say whether a
/// byte is in the set: one gives a row its bit, the other gives a column the bits of the rows
/// that hold a member there, and a byte is a member when the two share one. Looking sixteen
/// bytes up in a 16-entry table is a single instruction, and that holds for any set at all,
/// since each half has no more rows than a byte has bits.
#[derive(Debug, Clone, Copy)]
pub struct ByteFinder {
	set: ByteSet,
	/// For each half of the grid, the bits of the rows that hold a member in each column.
	low: [[u8; CHUNK]; 2],
	/// For each half of the grid, the bit of each of its rows that holds a member.
	high: [[u8; CHUNK]; 2],
}

impl ByteFinder {
	#[must_use]
	pub const fn new(set: ByteSet) -> Self {
		let mut low = [[0; CHUNK]; 2];
		let mut high = [[0; CHUNK]; 2];
		let mut row = 0;
		while row < CHUNK {
			let (half, bit) = (row / 8, 1 << (row % 8));
			let mut column = 0;
			while column < CHUNK {
				if set.0.contains(row * CHUNK + column) {
					high[half][row] = bit;
					low[half][column] |= bit;
				}
				column += 1;
			}
			row += 1;
		}
		Self { set, low, high }
	}

	/// The set this finds the members of.
	#[must_use]
	#[inline]
	pub fn set(&self) -> &ByteSet {
		&self.set
	}

	/// The offset of the first of `bytes` that is in the set, or their length if none is; as
	/// [`ByteSet::find_in`].
	#[must_use]
	#[inline]
	pub fn find_in(&self, bytes: &[u8]) -> usize {
		// A search often begins at a member, where the last one left off, and asking the set of
		// one byte is cheaper than getting as far as looking at sixteen.
		if bytes.first().is_none_or(|&first| self.set.contains(first)) {
			return 0;
		}

		if bytes.len() >= CHUNK {
			let level = Level::new();
			if looks_up_tables(level) {
				return dispatch!(level, simd => self.find_in_chunks(simd, bytes));
			}
		}

		self.set.find_in(bytes)
	}

	/// [`Self::find_in`] for at least a chunk of `bytes`, with the instructions of `simd`.
	#[expect(
		clippy::inline_always,
		reason = "it is compiled with the instructions of whatever it is inlined into"
	)]
	#[inline(always)]
	fn find_in_chunks<S: Simd>(&self, simd: S, bytes: &[u8]) -> usize {
		let tables = Tables {
			low: self.low.map(|table| u8x16::load_array(simd, table)),
			high: self.high.map(|table| u8x16::load_array(simd, table)),
		};

		let (chunks, rest) = bytes.as_chunks::<CHUNK>();
		for (index, chunk) in chunks.iter().enumerate() {
			if let Some(offset) = tables.first_in(simd, chunk) {
				return index * CHUNK + offset;
			}
		}
		// what is left is short of a chunk, so look at the last whole one, most of it again
		match bytes.last_chunk::<CHUNK>() {
			Some(chunk) if !rest.is_empty() => match tables.first_in(simd, chunk) {
				Some(offset) => bytes.len() - CHUNK + offset,
				None => bytes.len(),
			},
			_ => bytes.len(),
		}
	}
}

/// Whether `level` has an instruction that looks sixteen bytes up in a table. Without one each
/// byte is looked up on its own, which is slower than asking the set of each.
fn looks_up_tables(level: Level) -> bool {
	// SSE2, which every such processor has, is the one level with vectors and no such instruction
	#[cfg(any(target_arch = "x86", target_arch = "x86_64"))]
	return level.as_sse4_2().is_some();

	#[cfg(not(any(target_arch = "x86", target_arch = "x86_64")))]
	return !level.is_fallback();
}

/// The tables of a [`ByteFinder`], loaded for the instructions of `S`.
struct Tables<S: Simd> {
	low: [u8x16<S>; 2],
	high: [u8x16<S>; 2],
}

impl<S: Simd> Tables<S> {
	/// The offset of the first member of the set in `chunk`.
	#[expect(
		clippy::inline_always,
		reason = "it is compiled with the instructions of whatever it is inlined into"
	)]
	#[inline(always)]
	fn first_in(&self, simd: S, chunk: &[u8; CHUNK]) -> Option<usize> {
		let chunk = u8x16::load_array_ref(simd, chunk);
		let column = chunk & 0x0F;
		let row = chunk >> 4;
		let shared = (self.low[0].swizzle_dyn(column) & self.high[0].swizzle_dyn(row))
			| (self.low[1].swizzle_dyn(column) & self.high[1].swizzle_dyn(row));
		// a bit for each byte whose row and column share one
		let members = shared.simd_ne(0).to_bitmask();
		(members != 0).then(|| members.trailing_zeros() as usize)
	}
}

/// Byte length of the balanced `open`/`close` span at the start of `bytes`, counting both
/// delimiters, whatever the span encloses.
///
/// Returns `None` if `bytes` does not begin with `open` or if nothing closes the span. Depth
/// counting keeps this a single pass with no recursion. `open` and `close` must differ.
#[must_use]
pub fn balanced_span(bytes: &[u8], open: u8, close: u8) -> Option<usize> {
	debug_assert_ne!(
		open, close,
		"a span cannot open and close with the same byte"
	);

	if bytes.first() != Some(&open) {
		return None;
	}

	let mut depth = 0usize;

	for pos in memchr2_iter(open, close, bytes) {
		if bytes[pos] == open {
			depth += 1;
		} else {
			depth -= 1;
			if depth == 0 {
				return Some(pos + 1);
			}
		}
	}

	None
}

#[cfg(test)]
mod test {
	use super::balanced_span;

	/// Span the brackets at the start of `s`.
	fn brackets(s: &str) -> Option<usize> {
		balanced_span(s.as_bytes(), b'[', b']')
	}

	#[test]
	fn bit_set_keeps_adjacent_words_independent() {
		const SET: super::BitSet<3> = {
			let mut set = super::BitSet::new();
			set.insert(63);
			set.insert(64);
			set.insert(64);
			set.insert(191);
			set
		};
		for index in 0..192 {
			assert_eq!(SET.contains(index), matches!(index, 63 | 64 | 191));
		}
	}

	/// A finder agrees with its set wherever the first member is and however long the run is:
	/// in a whole chunk, in what is left after the last one, and in a run too short for any.
	#[test]
	fn finder_agrees_with_its_set() {
		use super::{ByteFinder, ByteSet};

		let set_of = |member: &dyn Fn(u8) -> bool| {
			let mut set = ByteSet::default();
			set.extend((0..=u8::MAX).filter(|&byte| member(byte)));
			set
		};
		let sets = [
			set_of(&|_| false),
			set_of(&|_| true),
			set_of(&|byte| byte % 2 == 0),
			set_of(&|byte| byte >> 4 == byte & 0x0F),
			set_of(&|byte| !byte.is_ascii()),
			set_of(&|byte| byte.is_ascii_punctuation() || byte >= 0xC0),
			set_of(&|byte| byte.wrapping_mul(167) % 5 == 0),
			set_of(&|byte| matches!(byte, 0x00 | 0x0F | 0x7F | 0x80 | 0xF0 | 0xFF)),
		];

		for set in sets {
			let finder = ByteFinder::new(set);
			let filler = (0..=u8::MAX).find(|&byte| !set.contains(byte));
			for byte in 0..=u8::MAX {
				// up to two chunks and what is left after them
				let mut bytes = [filler.unwrap_or(byte); 36];
				for len in 0..=bytes.len() {
					for at in 0..len {
						bytes[at] = byte;
						assert_eq!(
							finder.find_in(&bytes[..len]),
							set.find_in(&bytes[..len]),
							"{byte:#x} at {at} of {len}"
						);
						bytes[at] = filler.unwrap_or(byte);
					}
				}
			}
		}
	}

	#[test]
	fn byte_set_iterates_its_bytes_in_order() {
		let bytes = [0, 1, 63, 64, 127, 128, 200, 255];
		let mut set = super::ByteSet::default();
		set.extend(bytes.into_iter().rev());
		assert_eq!(set.iter().collect::<Vec<_>>(), bytes);
		assert_eq!(super::ByteSet::default().iter().count(), 0);
	}

	#[test]
	fn spans_a_pair_and_its_nesting() {
		assert_eq!(brackets("[]"), Some(2));
		assert_eq!(brackets("[a]"), Some(3));
		assert_eq!(brackets("[[a][b]]rest"), Some(8));
	}

	#[test]
	fn needs_an_opener_and_a_close() {
		assert_eq!(brackets("a[]"), None);
		assert_eq!(brackets(""), None);
		assert_eq!(brackets("[a"), None);
		assert_eq!(brackets("[[a]"), None);
	}

	/// A span may run past a close that a deeper level already claimed.
	#[test]
	fn closes_at_matching_depth() {
		assert_eq!(brackets("[a[b]c]d"), Some(7));
	}

	/// Nothing between the delimiters is off limits, newlines included.
	#[test]
	fn crosses_any_content() {
		assert_eq!(brackets("[a b\nc]"), Some(7));
	}
}
