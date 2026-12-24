//! What a parse reads off the whole string an [`Input`] was derived from.
//!
//! This lives under [`Input`] because it reads what precedes an input's position as well as what
//! follows, which parsers themselves have no business doing.

use memchr::{memchr2_iter, memrchr};
use rustc_hash::FxHashMap;

use super::Input;

/// What a parse has read off its source string: answers about the whole of it that many parsers
/// ask from many positions, each read once.
///
/// Every answer is kept for the source and the bytes it was last asked of, so one index serves one
/// source at a time, and asking about another source or other bytes reads again.
#[derive(Debug, Default)]
pub struct SourceIndex {
	/// See [`BracketPairs`].
	pairs: BracketPairs,
	/// For [`Self::has_byte`].
	last_byte: Last<u8>,
	/// For [`Self::has_pair_then`].
	last_pair: Last<([u8; 2], u8)>,
}

impl SourceIndex {
	/// The length of the balanced `open`..`close` span that begins `input`: from an `open` to the
	/// `close` that brings the depth back to zero. [`None`] if `input` does not begin with `open`
	/// or nothing closes the span.
	#[inline]
	pub fn balanced_span(&mut self, input: &Input, open: u8, close: u8) -> Option<usize> {
		self.pairs.span(input, open, close)
	}

	/// Whether `byte` occurs anywhere from `input` on.
	#[inline]
	pub fn has_byte(&mut self, input: &Input, byte: u8) -> bool {
		self.last_byte
			.ahead(input, byte, |source| memrchr(byte, source))
	}

	/// Whether the two bytes of `pair` occur side by side anywhere from `input` on, with `then`
	/// somewhere after them.
	#[inline]
	pub fn has_pair_then(&mut self, input: &Input, pair: [u8; 2], then: u8) -> bool {
		self.last_pair.ahead(input, (pair, then), |source| {
			memrchr(then, source).and_then(|then| last_pair(&source[..then], pair))
		})
	}
}

/// Where every bracket pair in one source string closes.
///
/// A parser that skips a pair whole is tried from every opener: in Markdown, each `[` in a run of
/// them begins a masked link whose text starts by skipping the pair the next `[` opens. Read on
/// its own each skip runs to its close, or to the end of the source when there is none, so a run
/// of openers reads the source once apiece. Pairing the whole source in one pass answers all of
/// them.
///
/// Where an opener's pair closes depends only on the source: counting depth from the opener, the
/// close is the first to bring it back to zero, which is the close a stack of every opener in the
/// source gives it, whatever precedes it.
#[derive(Debug, Default)]
struct BracketPairs {
	/// What [`Self::ends`] was read from: the source's address and length, and the pair's bytes.
	/// The source outlives the parse that holds this, so its address is its identity.
	key: Option<(usize, usize, u8, u8)>,
	/// The offset just past the close of each closed pair, by its opener's offset.
	///
	/// Not seeded at random like the std default, so that a parse does the same work every time.
	/// The hash is not collision-resistant, but offsets are distinct and within the source, so
	/// crowding them together on purpose costs a lookup on the order of √len probes at most. Do not
	/// key this on message content, which could be chosen to collide without limit.
	ends: FxHashMap<usize, usize>,
}

impl BracketPairs {
	/// See [`SourceIndex::balanced_span`].
	fn span(&mut self, input: &Input, open: u8, close: u8) -> Option<usize> {
		let (source, at) = input.position();
		let key = (source.as_ptr() as usize, source.len(), open, close);
		if self.key != Some(key) {
			self.key = Some(key);
			self.ends.clear();
			let bytes = source.as_bytes();
			let mut openers = Vec::new();
			for pos in memchr2_iter(open, close, bytes) {
				if bytes[pos] == open {
					openers.push(pos);
				} else if let Some(opener) = openers.pop() {
					self.ends.insert(opener, pos + 1);
				}
			}
		}
		self.ends.get(&at).map(|end| end - at)
	}
}

/// Where something last occurs in one source string.
///
/// Syntax that cannot match without something after it is asked for at every position that could
/// begin it: whatever is written between `<` and `>` needs a `>`, and a masked link a `](` with
/// a `)` somewhere after that. Looking from each position reads the rest of the source every
/// time. The last occurrence in the source answers for every position at once: there is one ahead
/// of a position exactly when the last is not behind it.
#[derive(Debug, Default)]
struct Last<N> {
	/// What [`Self::offset`] was read from: the source's address and length, and what was looked
	/// for. The source outlives the parse that holds this, so its address is its identity.
	key: Option<(usize, usize, N)>,
	/// The offset of the last occurrence, if there is one.
	offset: Option<usize>,
}

impl<N: Copy + PartialEq> Last<N> {
	/// Whether `needle` occurs anywhere from `input` on, where `find` gives the offset of its last
	/// occurrence in a whole source.
	fn ahead(
		&mut self,
		input: &Input,
		needle: N,
		find: impl FnOnce(&[u8]) -> Option<usize>,
	) -> bool {
		let (source, at) = input.position();
		let key = (source.as_ptr() as usize, source.len(), needle);
		if self.key != Some(key) {
			self.key = Some(key);
			self.offset = find(source.as_bytes());
		}
		self.offset.is_some_and(|last| last >= at)
	}
}

/// The offset of the last place in `bytes` where the two bytes of `pair` sit side by side.
///
/// Found by its first byte, searching backwards. A forward search for the pair is the faster one,
/// but it would stop at every pair on its way to the last.
fn last_pair(bytes: &[u8], [first, second]: [u8; 2]) -> Option<usize> {
	let mut end = bytes.len();
	while let Some(at) = memrchr(first, &bytes[..end]) {
		if bytes.get(at + 1) == Some(&second) {
			return Some(at);
		}
		end = at;
	}
	None
}

#[cfg(test)]
mod test {
	use discord_markdown_bytes::balanced_span;

	use super::{BracketPairs, SourceIndex};
	use crate::Input;

	/// The pairs matched for a whole source are the ones [`balanced_span`] finds from each offset
	/// of it, for every string of brackets up to a length and a few longer ones.
	#[test]
	fn bracket_pairs_agree_with_balanced_span() {
		let mut sources = vec![
			"a [b [c] d] e] f [g".to_owned(),
			"[é[\n]]é[".to_owned(),
			"]]][[[]".to_owned(),
		];
		for len in 0..=10u32 {
			for bits in 0..1u32 << len {
				sources.push(
					(0..len)
						.map(|bit| if bits >> bit & 1 == 0 { '[' } else { ']' })
						.collect(),
				);
			}
		}

		for source in &sources {
			let mut pairs = BracketPairs::default();
			let mut input = Input::from(source.as_str());
			while !input.is_empty() {
				assert_eq!(
					pairs.span(&input, b'[', b']'),
					balanced_span(input.as_bytes(), b'[', b']'),
					"{source:?} at {}",
					input.start
				);
				input.any_char().expect("the input is not empty");
			}
		}
	}

	/// One [`BracketPairs`] read against a second source matches that source's pairs, not the
	/// first's.
	#[test]
	fn bracket_pairs_follow_the_source() {
		let mut pairs = BracketPairs::default();
		assert_eq!(pairs.span(&Input::from("[a]"), b'[', b']'), Some(3));
		assert_eq!(pairs.span(&Input::from("[ab"), b'[', b']'), None);
		assert_eq!(pairs.span(&Input::from("[[]]"), b'[', b']'), Some(4));
	}

	/// What is ahead of a position is what the rest of the source holds from there, at every
	/// position of it.
	#[test]
	fn occurrences_ahead_agree_with_a_search_from_each_position() {
		for source in ["", "a>b](c)d>e](f", "](", "]()", ")](", "]](()", "é](é)é>é"] {
			let mut index = SourceIndex::default();
			let mut input = Input::from(source);
			loop {
				let rest = input.content;
				assert_eq!(
					index.has_byte(&input, b'>'),
					rest.contains('>'),
					"{source:?} at {}",
					input.start
				);
				assert_eq!(
					index.has_pair_then(&input, *b"](", b')'),
					rest.find("](")
						.is_some_and(|pair| rest[pair + 2..].contains(')')),
					"{source:?} at {}",
					input.start
				);
				if input.any_char().is_err() {
					break;
				}
			}
		}
	}

	/// One index asked about a second source, or other bytes, answers for those.
	#[test]
	fn occurrences_follow_the_source_and_the_bytes() {
		let mut index = SourceIndex::default();
		assert!(index.has_byte(&Input::from("a>"), b'>'));
		assert!(!index.has_byte(&Input::from("a<"), b'>'));
		assert!(index.has_byte(&Input::from("a<"), b'<'));
		assert!(index.has_pair_then(&Input::from("[a](b)"), *b"](", b')'));
		assert!(!index.has_pair_then(&Input::from("[a](b>"), *b"](", b')'));
		assert!(index.has_pair_then(&Input::from("[a](b>"), *b"](", b'>'));
	}
}
