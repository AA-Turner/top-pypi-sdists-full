//! Pairing delimiter runs into ranges.

use super::delim::{Delim, DelimChar, DelimCharStruct, Flanking, Neighbor, Offset, SpoilerState};
use crate::{node::modifier::ModifierKind, syntax::SyntaxSet};
use tracing::Level;

pub type RangeId = usize;

#[derive(Debug, Clone, Copy)]
pub struct RangeInfo {
	pub kind: ModifierKind,
	/// The tokens it opens and closes at.
	pub tokens: (usize, usize),
	/// How many characters it spends at each end.
	pub chars: usize,
	/// The innermost range around it; set by [`nest`].
	pub parent: Option<RangeId>,
	/// How many ranges it is inside, itself included; set by [`nest`].
	pub depth: usize,
}

/// Every range of a scope, which nest as a tree.
#[derive(Debug, Default)]
pub struct RangeTree(Vec<RangeInfo>);

impl RangeTree {
	#[must_use]
	pub fn len(&self) -> usize {
		self.0.len()
	}

	#[must_use]
	pub fn is_empty(&self) -> bool {
		self.0.is_empty()
	}

	/// `range` and the ranges around it, innermost first.
	pub fn ancestors(&self, range: Option<RangeId>) -> impl Iterator<Item = RangeId> {
		std::iter::successors(range, |&range| self[range].parent)
	}
}

impl std::ops::Index<RangeId> for RangeTree {
	type Output = RangeInfo;

	fn index(&self, range: RangeId) -> &RangeInfo {
		&self.0[range]
	}
}

/// What became of one [`Delim`] once matched: the ranges it closes, innermost first, and opens,
/// outermost first -- each in document order -- and the characters left over, which sit between
/// the two and are text.
#[derive(Debug, Clone, Copy, Default)]
pub struct Matched<'a> {
	pub closes: &'a [RangeId],
	pub opens: &'a [RangeId],
	pub leftover: usize,
}

/// Where one delimiter's [`Matched`] is kept in a [`Matches`].
#[derive(Debug, Clone, Copy, Default)]
struct Entry {
	/// Where it starts.
	start: Offset,
	/// Where its ranges begin in [`Matches::closes`] and in [`Matches::opens`]. Each list runs to
	/// where the next delimiter's begins.
	closes: usize,
	opens: usize,
	leftover: usize,
}

/// What became of each delimiter of a scope.
///
/// The ranges every delimiter closes are kept in one list and the ranges every delimiter opens in
/// another, each delimiter's side by side, rather than in a pair of lists per delimiter.
#[derive(Debug, Default)]
pub struct Matches {
	/// One for each delimiter, in document order, and one more that ends the last.
	entries: Vec<Entry>,
	closes: Vec<RangeId>,
	opens: Vec<RangeId>,
}

/// Sequential access for a pass that visits every delimiter of a scope in document order; see
/// [`Matches::cursor`].
#[derive(Debug)]
pub struct MatchCursor<'a> {
	matches: &'a Matches,
	next: usize,
}

impl<'a> MatchCursor<'a> {
	/// What became of `delim`, which must be the next delimiter in document order: the first on
	/// the first call, and the one after the last taken from then on.
	///
	/// # Panics
	/// If every delimiter has been taken already, or, in a debug build, if `delim` is not the
	/// next one.
	pub fn take(&mut self, delim: &Delim) -> Matched<'a> {
		let index = self.next;
		debug_assert_eq!(self.matches.entries[index].start, delim.start);
		self.next += 1;
		self.matches.get(index)
	}

	/// Check that the pass took every delimiter.
	///
	/// # Panics
	/// In a debug build, if any is left.
	pub fn assert_finished(&self) {
		debug_assert_eq!(self.next, self.matches.len());
	}
}

impl Matches {
	/// How many delimiters were paired.
	#[must_use]
	pub fn len(&self) -> usize {
		self.entries.len().saturating_sub(1)
	}

	#[must_use]
	pub fn is_empty(&self) -> bool {
		self.len() == 0
	}

	/// How many characters of the `index`th delimiter are left over.
	///
	/// # Panics
	/// If there are not that many delimiters.
	#[must_use]
	pub fn leftover(&self, index: usize) -> usize {
		self.entries[index].leftover
	}

	/// What became of the `index`th delimiter.
	fn get(&self, index: usize) -> Matched<'_> {
		let (entry, next) = (self.entries[index], self.entries[index + 1]);
		Matched {
			closes: &self.closes[entry.closes..next.closes],
			opens: &self.opens[entry.opens..next.opens],
			leftover: entry.leftover,
		}
	}

	/// Record what each of `tokens` has left over: its run, less what every one of `ranges` that
	/// it still opens or closes spends there.
	fn spend(&mut self, tokens: &[Token], ranges: &[RangeInfo]) {
		for (token, entry) in tokens.iter().zip(&mut self.entries) {
			entry.leftover = token.delim.len;
		}
		for range in ranges.iter().filter(|range| range.depth <= MAX_RANGE_DEPTH) {
			self.entries[range.tokens.0].leftover -= range.chars;
			self.entries[range.tokens.1].leftover -= range.chars;
		}
	}

	/// Drop every range but those `kept` accepts from what each delimiter closes and opens.
	fn retain(&mut self, kept: impl Fn(RangeId) -> bool) {
		// Each list is compacted in place: what is kept moves down to where the last delimiter's
		// ended, which is never past where it was read from.
		let (mut closes, mut opens) = (0, 0);
		let (mut close_at, mut open_at) = (0, 0);
		for index in 0..self.len() {
			let next = self.entries[index + 1];
			self.entries[index].closes = closes;
			self.entries[index].opens = opens;
			for at in close_at..next.closes {
				let id = self.closes[at];
				if kept(id) {
					self.closes[closes] = id;
					closes += 1;
				}
			}
			for at in open_at..next.opens {
				let id = self.opens[at];
				if kept(id) {
					self.opens[opens] = id;
					opens += 1;
				}
			}
			(close_at, open_at) = (next.closes, next.opens);
		}
		let last = self.len();
		self.entries[last].closes = closes;
		self.entries[last].opens = opens;
		self.closes.truncate(closes);
		self.opens.truncate(opens);
	}

	/// A cursor at the first delimiter, for a pass that visits each of them in document order.
	#[must_use]
	pub fn cursor(&self) -> MatchCursor<'_> {
		MatchCursor {
			matches: self,
			next: 0,
		}
	}

	/// What became of each delimiter, in document order.
	pub fn iter(&self) -> impl Iterator<Item = Matched<'_>> {
		(0..self.len()).map(|index| self.get(index))
	}
}

/// How deeply ranges can nest. Deeper ones are left as text: every pass over the rebuilt tree
/// recurses through them, and nothing written by hand nests anywhere near this far.
pub const MAX_RANGE_DEPTH: usize = 32;

/// A delimiter with the characters around it, which decide whether it can open or close.
#[derive(Debug)]
pub struct Token {
	pub delim: Delim,
	pub prev: Neighbor,
	pub next: Neighbor,
	/// How many leaves come before it, so that a pair with nothing between them can be refused.
	pub leaves: usize,
	/// Whether it comes straight after a detected URL, which only left it out in case it closes
	/// something; see [`Token::flanking`].
	pub after_url: bool,
}

impl Token {
	/// A run straight after a detected URL can close a modifier opened before the URL, as in
	/// `_https://example.com_`, but never opens one: it is the URL's own, unless something was
	/// waiting for it.
	fn flanking(&self, spoiler: SpoilerState) -> Flanking {
		let flanking = self
			.delim
			.ch
			.flanking(self.delim.len, self.prev, self.next, spoiler);
		Flanking {
			opens: flanking.opens && !self.after_url,
			..flanking
		}
	}
}

/// The second pass: pair delimiters with a stack, as the `CommonMark` emphasis algorithm does.
#[must_use]
#[tracing::instrument(level = Level::TRACE, skip_all, fields(tokens = tokens.len(), ranges))]
pub fn pair(tokens: &[Token], allowed: SyntaxSet) -> (Matches, RangeTree) {
	#[derive(Clone, Copy)]
	struct Opener {
		token: usize,
		remaining: usize,
		ch: DelimChar,
		/// Where the opener of the same character before this one is in the stack.
		before: Option<usize>,
	}

	// most scopes hold no delimiter, and so nothing to pair
	if tokens.is_empty() {
		return (Matches::default(), RangeTree::default());
	}

	let mut entries = vec![Entry::default(); tokens.len() + 1];
	// A delimiter closes its ranges while it is the one being read, so they land side by side.
	let mut closes: Vec<RangeId> = Vec::new();
	let mut ranges: Vec<RangeInfo> = Vec::new();
	// Every opener, in document order, and where each character's latest is among them, so a
	// closer finds its opener without a search. A search that refused a pair and left the openers
	// alone would repeat for every closer.
	let mut openers: Vec<Opener> = Vec::new();
	let mut latest = DelimCharStruct::<Option<usize>>::default();

	let closer_after = closers_after(tokens);

	for (index, token) in tokens.iter().enumerate() {
		let Delim { ch, len, .. } = token.delim;
		let spoiler = if latest.pipe.is_none() {
			SpoilerState::Closed
		} else {
			SpoilerState::Open
		};
		let flanking = token.flanking(spoiler);
		let mut remaining = len;
		let first_close = closes.len();
		entries[index].start = token.delim.start;
		entries[index].closes = first_close;

		while flanking.closes && remaining > 0 {
			let Some(at) = *latest.get(&ch) else {
				break;
			};
			let opener = openers[at];
			// A range must hold something -- some text, or a delimiter that will be -- or its
			// delimiters would vanish.
			if index == opener.token + 1 && tokens[opener.token].leaves == token.leaves {
				break;
			}
			// A run followed by whitespace, like the `***` ending `**a *b.***`, closes what it can:
			// anything it opened would begin with that whitespace.
			if flanking.opens
				&& !token.next.is_whitespace()
				&& ch.opens_instead(remaining, opener.remaining, closer_after[index], allowed)
			{
				break;
			}
			let Some(kind) = ch.spend(remaining, opener.remaining, allowed) else {
				break;
			};
			let used = kind.delimiter_len();
			// whatever opened since can no longer close here, and stays text
			for other in openers.drain(at + 1..).rev() {
				*latest.get_mut(&other.ch) = other.before;
			}

			// Another pair between the same two runs, like the outer bold of `****x****`, would
			// only nest a node inside one of its own kind. Leave the rest of the runs as text.
			let previous = closes[first_close..].last().copied();
			if previous.is_some_and(|id| {
				ranges[id].tokens == (opener.token, index) && ranges[id].kind == kind
			}) {
				break;
			}
			let id = ranges.len();
			ranges.push(RangeInfo {
				kind,
				tokens: (opener.token, index),
				chars: used,
				parent: None,
				depth: 0,
			});
			closes.push(id);

			// the opener is now the last of them all
			if opener.remaining > used {
				openers[at].remaining -= used;
			} else {
				openers.pop();
				*latest.get_mut(&ch) = opener.before;
			}
			remaining -= used;
		}

		if flanking.opens && remaining > 0 {
			let latest = latest.get_mut(&ch);
			let before = latest.replace(openers.len());
			openers.push(Opener {
				token: index,
				remaining,
				ch,
				before,
			});
		}
	}
	entries[tokens.len()].closes = closes.len();

	let opens = opened(&mut entries, &ranges);
	debug_assert!(
		tokens.is_sorted_by(|a, b| a.delim.start < b.delim.start),
		"tokens are in document order"
	);
	let mut matches = Matches {
		entries,
		closes,
		opens,
	};
	nest(&mut matches, &mut ranges);
	matches.spend(tokens, &ranges);

	tracing::Span::current().record("ranges", ranges.len());
	(matches, RangeTree(ranges))
}

/// The longest run of the same character after each token that could close.
fn closers_after(tokens: &[Token]) -> Vec<usize> {
	let mut closer_after = vec![0; tokens.len()];
	let mut longest = DelimCharStruct::<usize>::default();
	for (index, token) in tokens.iter().enumerate().rev() {
		let ch = token.delim.ch;
		closer_after[index] = *longest.get(&ch);
		if token.flanking(SpoilerState::Closed).closes {
			let longest = longest.get_mut(&ch);
			*longest = (*longest).max(token.delim.len);
		}
	}
	closer_after
}

/// The ranges every delimiter opens, each delimiter's side by side and outermost first, with
/// where each one's begin recorded in `entries`.
///
/// An opener's ranges are paired one closer at a time, so they are gathered here: count each
/// opener's, which gives where its list ends, then fill each list from its end. An opener's
/// innermost range is paired first, and nesting and reconstruction read each opener from
/// outermost to innermost, so filling backwards is the order they want.
fn opened(entries: &mut [Entry], ranges: &[RangeInfo]) -> Vec<RangeId> {
	for range in ranges {
		entries[range.tokens.0].opens += 1;
	}
	let mut end = 0;
	for entry in entries.iter_mut() {
		end += entry.opens;
		entry.opens = end;
	}
	let mut opens = vec![0; ranges.len()];
	for (id, range) in ranges.iter().enumerate() {
		let entry = &mut entries[range.tokens.0];
		entry.opens -= 1;
		opens[entry.opens] = id;
	}
	opens
}

/// Record how the ranges nest, and leave every range nested deeper than [`MAX_RANGE_DEPTH`] as
/// text. Ranges are well nested, so whatever such a range encloses is deeper still, and goes with
/// it.
fn nest(matches: &mut Matches, ranges: &mut [RangeInfo]) {
	let mut open: Option<RangeId> = None;
	for matched in matches.iter() {
		for &id in matched.closes {
			debug_assert_eq!(open, Some(id), "ranges are well nested");
			open = ranges[id].parent;
		}
		for &id in matched.opens {
			ranges[id].parent = open;
			ranges[id].depth = open.map_or(0, |parent| ranges[parent].depth) + 1;
			open = Some(id);
		}
	}

	if ranges.iter().any(|range| range.depth > MAX_RANGE_DEPTH) {
		matches.retain(|id| ranges[id].depth <= MAX_RANGE_DEPTH);
	}
}
