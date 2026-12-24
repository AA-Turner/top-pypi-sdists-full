//! Modifiers as style ranges.
//!
//! Instead of parsing a modifier's content recursively, parsing records each run of modifier
//! delimiters as a [`Delim`] token and carries on, writing the message as a flat run of
//! [`Event`]s. [`resolve`] then pairs the tokens across the whole message with a delimiter stack,
//! and builds the finished tree from the events with each pair applied as a range: wrapping the
//! inline content it covers, and splitting at every block, so no modifier holds a block. Nothing
//! about a modifier depends on where it sits relative to other rules.

pub mod delim;
pub mod lossless;
pub mod pair;

use crate::{
	lossless::LinkKind,
	node::{
		Block, Container, Element, Event, Events, Id, Ids, Inline, Inlines, SpannedBlock,
		SpannedElement, SpannedEvent, SpannedInline,
		block::{Heading, List, Subtext, list::item::Item},
		event, flatten, flatten_owned,
		inline::link::Link,
	},
	span::{Span, Spanned},
	syntax::SyntaxSet,
};
use delim::{Delim, Neighbor, Offset};
use pair::{MatchCursor, Matched, Matches, RangeId, RangeTree, Token, pair};
use tracing::Level;

/// What [`resolve`] does with a delimiter run that the parse could only guess was one, but that
/// matched nothing: an opener that block syntax was recognized after, or a run straight after a
/// detected URL.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Unmatched {
	/// Fail with its offset, so the caller can parse again knowing it is not a delimiter.
	Reject,
	/// Leave it as text where it stands.
	Text,
}

/// The events of a message from where a read of them has reached, each handed over as it is
/// passed.
type Rest<'data, S> = std::vec::IntoIter<SpannedEvent<'data, S>>;

/// The first pass: every delimiter in document order, with the characters around it.
struct Collect {
	tokens: Vec<Token>,
	/// Where the tokens still waiting for the character after them begin.
	pending: usize,
	/// The last character before the current position; a line ending at the start of a block.
	prev: Neighbor,
	/// How many leaves the read has passed.
	leaves: usize,
	/// Whether the last thing the read passed was a detected URL.
	after_url: bool,
}

impl Collect {
	/// A read that has passed nothing yet. A token still pending at the end keeps the line ending
	/// it was created with.
	fn new() -> Self {
		Self {
			tokens: Vec::new(),
			pending: 0,
			prev: Neighbor::LINE_END,
			leaves: 0,
			after_url: false,
		}
	}

	/// Move past something beginning with `first` and ending with `last`.
	fn chars(&mut self, first: Neighbor, last: Neighbor) {
		for token in &mut self.tokens[self.pending..] {
			token.next = first;
		}
		self.pending = self.tokens.len();
		self.prev = last;
	}

	/// Read the events of a message in document order, recording every delimiter in them.
	#[tracing::instrument(name = "collect", level = Level::TRACE, skip_all)]
	fn events<S: Span>(&mut self, events: &[SpannedEvent<'_, S>]) {
		for event in events {
			match &event.value {
				Event::Piece(piece) => self.piece(piece),
				// A delimiter just before a block reads the first character in it, as `*` does in
				// `*1. foo`, and one beginning a block reads the line ending before it.
				Event::Open { .. } => {
					self.after_url = false;
					self.prev = Neighbor::LINE_END;
				}
				// A delimiter ending a block reads the line ending after it. So does one beside a
				// blank line, which is never wrapped, so it does not count as a leaf: a range
				// holding nothing else, like the one `**\n\n**` would make, wraps nothing at all.
				Event::Close { .. } | Event::Empty => {
					self.after_url = false;
					self.chars(Neighbor::LINE_END, Neighbor::LINE_END);
				}
			}
		}
	}

	/// Read a sequence of inline content, like link text, recording every delimiter in it.
	fn seq<S: Span>(&mut self, seq: &[SpannedElement<'_, S>]) {
		for piece in seq {
			self.piece(&piece.value);
		}
	}

	/// Move past `piece`: a delimiter, which is recorded, or a leaf, which counts as one and
	/// reads as its first and last characters.
	fn piece<S: Span>(&mut self, piece: &Element<'_, S>) {
		let after_url = std::mem::take(&mut self.after_url);
		match piece {
			Element::Delim(delim) => return self.delim(*delim, after_url),
			Element::Text(text) => {
				if let (Some(first), Some(last)) = (text.chars().next(), text.chars().last()) {
					self.chars(Neighbor::Char(first), Neighbor::Char(last));
				}
			}
			Element::Link(link) => {
				self.chars(Neighbor::Atom, Neighbor::Atom);
				self.after_url = link.kind == LinkKind::Detected;
			}
			_ => self.chars(Neighbor::Atom, Neighbor::Atom),
		}
		self.leaves += 1;
	}

	/// Record `delim` as a token, with the character before it; the one after it is filled in by
	/// whatever comes next.
	fn delim(&mut self, delim: Delim, after_url: bool) {
		let prev = self.prev;
		let ch = Neighbor::Char(delim.ch.char());
		self.chars(ch, ch);
		// a scope with one delimiter has a few, to pair with it
		if self.tokens.capacity() == 0 {
			self.tokens.reserve(8);
		}
		self.tokens.push(Token {
			delim,
			prev,
			next: Neighbor::LINE_END,
			leaves: self.leaves,
			after_url,
		});
		// a delimiter alone on its line has a line ending after it, which the line consumed
		if delim.alone {
			self.chars(Neighbor::LINE_END, Neighbor::LINE_END);
		}
	}

	/// The second pass: pair what was recorded.
	///
	/// # Errors
	/// As [`resolve`].
	fn pair(
		self,
		allowed: SyntaxSet,
		unmatched: Unmatched,
	) -> Result<(Matches, RangeTree), Vec<Offset>> {
		let tokens = self.tokens;
		let (matches, ranges) = pair(&tokens, allowed);

		if unmatched == Unmatched::Reject {
			let unmatched: Vec<Offset> = tokens
				.iter()
				.enumerate()
				.filter(|(index, token)| {
					(token.delim.before_block || token.after_url)
						&& matches.leftover(*index) == token.delim.len
				})
				.map(|(_, token)| token.delim.start)
				.collect();
			if !unmatched.is_empty() {
				return Err(unmatched);
			}
		}

		Ok((matches, ranges))
	}
}

/// A modifier being built: one range, around the pieces of one sequence that it covers.
struct Frame<'data, S: Span> {
	range: RangeId,
	content: Vec<SpannedInline<'data, S>>,
	/// What the range's delimiters span, of those directly in the sequence, which the modifier
	/// takes in.
	delimiters: Option<S>,
}

/// The last pass: build the tree with every range applied.
///
/// A range covers every leaf between its delimiters, in whatever blocks those are, and is wrapped
/// inside each sequence of inline content that holds any of them, so no modifier holds a block.
/// The read knows which ranges are open at each leaf it passes, so it builds each sequence's
/// modifiers as it goes: one is begun at the first leaf its range covers there, and finished
/// where the range closes or the sequence ends.
struct Rebuild<'a, 'data, S: Span> {
	matches: MatchCursor<'a>,
	ranges: &'a RangeTree,
	allowed: SyntaxSet,
	/// The id of range zero; range `n` has its `n`th.
	base: Id,
	/// The ids of the parse, for the link text resolved inside this scope.
	ids: &'a mut Ids,
	/// The innermost range open where the read is.
	open: Option<RangeId>,
	/// The modifiers around where the read is in the sequence of inline content it is in,
	/// outermost first: each is a piece of the one before it, and the first is a piece of the
	/// sequence. Empty between sequences.
	frames: Vec<Frame<'data, S>>,
	/// The ranges that a delimiter directly in that sequence opened, with its span.
	opened: Vec<(RangeId, S)>,
	/// Whether that sequence, as built so far, is one that [`flatten`] would change: with text
	/// beside text, a modifier beside one it merges with, or one inside its own kind.
	unflat: bool,
}

impl<'a, 'data, S: Span> Rebuild<'a, 'data, S> {
	/// A rebuild of `ranges`, claiming their spoiler ids from `ids`.
	fn new(
		matches: &'a Matches,
		ranges: &'a RangeTree,
		allowed: SyntaxSet,
		ids: &'a mut Ids,
	) -> Self {
		// claimed before rebuilding, so link text resolved along the way takes ids after these
		let base = ids.reserve(ranges.len());
		Self {
			matches: matches.cursor(),
			ranges,
			allowed,
			base,
			ids,
			open: None,
			frames: Vec::new(),
			opened: Vec::new(),
			unflat: false,
		}
	}

	/// Build the blocks that `events` begin with, up to where the container holding them closes
	/// or the events end. No range is wrapped around a block, only inside it.
	#[tracing::instrument(name = "rebuild_blocks", level = Level::TRACE, skip_all)]
	fn blocks(&mut self, events: &mut Rest<'data, S>) -> Vec<SpannedBlock<'data, S>> {
		let mut blocks = Vec::with_capacity(event::children(events.as_slice()));
		while events
			.as_slice()
			.first()
			.is_some_and(|event| !matches!(event.value, Event::Close { .. }))
		{
			let Some(event) = events.next() else {
				break;
			};
			blocks.extend(self.block(event, events));
		}
		blocks
	}

	/// Build the block that `event` begins, with the rest of it from `events`. [`None`] for a
	/// paragraph left with nothing in it.
	fn block(
		&mut self,
		event: SpannedEvent<'data, S>,
		events: &mut Rest<'data, S>,
	) -> Option<SpannedBlock<'data, S>> {
		let Spanned { value, span } = event;
		let (container, len) = match value {
			Event::Open { container, len } => (container, len),
			Event::Empty => {
				return Some(Spanned {
					value: Block::Empty,
					span,
				});
			}
			// Inline content among blocks -- leftover delimiters, the only kind the grammar puts
			// here -- gets a paragraph, with the ranges around it inside. They span what they
			// hold: a delimiter among blocks is in no sequence of inline content.
			Event::Piece(piece) => {
				let (inline, around) = match piece {
					Element::Delim(delim) => {
						let matched = self.matches.take(&delim);
						self.close(matched);
						// leftover characters sit between what it closes and what it opens
						let around = self.open;
						self.open(matched);
						if matched.leftover == 0 {
							return None;
						}
						(Inline::Text(delim.ch.run(matched.leftover)), around)
					}
					piece => (self.atom(piece), self.open),
				};
				let mut content = vec![Spanned {
					value: inline,
					span: span.clone(),
				}];
				for range in self.ranges.ancestors(around) {
					content = vec![self.modifier(range, content, span.clone(), None)];
				}
				flatten(&mut content);
				return Some(Spanned {
					value: Block::Paragraph(Spanned {
						value: content,
						span: span.clone(),
					}),
					span,
				});
			}
			Event::Close { .. } => unreachable!("a container closes after its content"),
		};

		let (value, span) = match container {
			Container::Paragraph => {
				let (content, span) = self.inline_content(events, len);
				// nothing but delimiters, all of which were spent
				if content.value.is_empty() {
					return None;
				}
				(Block::Paragraph(content), span)
			}
			Container::Heading { level } => {
				let (content, span) = self.inline_content(events, len);
				(Block::Heading(Heading { level, content }), span)
			}
			Container::Subtext => {
				let (content, span) = self.inline_content(events, len);
				(Block::Subtext(Subtext { content }), span)
			}
			Container::Quote(_) => {
				let content = self.blocks(events);
				let (span, content_span) = closed(events);
				let content = Spanned {
					value: content,
					span: content_span,
				};
				(Block::Quote(content), span)
			}
			Container::List(kind) => {
				let mut items = Vec::with_capacity(event::children(events.as_slice()));
				while events
					.as_slice()
					.first()
					.is_some_and(|event| matches!(event.value, Event::Open { .. }))
				{
					events.next();
					let content = self.blocks(events);
					let (_, span) = closed(events);
					items.push(Item {
						content: Spanned {
							value: content,
							span,
						},
					});
				}
				let (span, items_span) = closed(events);
				let items = Spanned {
					value: items,
					span: items_span,
				};
				(Block::List(List { kind, items }), span)
			}
			Container::Item => unreachable!("an item is read by its list"),
		};
		Some(Spanned { value, span })
	}

	/// Build the content of a container of inline content that `events` begin with, which is
	/// `len` events to where it closes, and move past that. Returns what the container spans
	/// too.
	fn inline_content(
		&mut self,
		events: &mut Rest<'data, S>,
		len: usize,
	) -> (Inlines<'data, S>, S) {
		// everything before where it closes is a piece
		let count = len - 1;
		let delims = events.as_slice()[..count]
			.iter()
			.any(|event| matches!(event.value, Event::Piece(Element::Delim(_))));
		let pieces = events.by_ref().take(count).map(|event| match event.value {
			Event::Piece(piece) => Spanned {
				value: piece,
				span: event.span,
			},
			_ => unreachable!("a container of inline content holds pieces of it"),
		});

		// Where no range covers any of it, each piece stands as it is: in a scope that pairs no
		// range, where a delimiter is all leftover, or under no open range and with no delimiter
		// to open one.
		let content = if self.ranges.is_empty() || (self.open.is_none() && !delims) {
			let mut content = Vec::with_capacity(count);
			for piece in pieces {
				content.extend(self.plain(piece));
			}
			// The pieces were read with the text among them joined, so only what a delimiter
			// left over is still to merge.
			if delims {
				flatten(&mut content);
			}
			content
		} else {
			let mut content = self.wrapped(pieces, count);
			// most markup is written as it is kept, with nothing in it to merge or collapse
			if self.unflat {
				flatten(&mut content);
			} else {
				debug_assert_eq!(flatten_owned(content.clone()), content);
			}
			content
		};

		let (span, content_span) = closed(events);
		let content = Spanned {
			value: content,
			span: content_span,
		};
		(content, span)
	}

	/// Move past the ranges a delimiter closes.
	fn close(&mut self, matched: Matched<'_>) {
		if let Some(&outer) = matched.closes.last() {
			self.open = self.ranges[outer].parent;
		}
	}

	/// Move into the ranges a delimiter opens.
	fn open(&mut self, matched: Matched<'_>) {
		if let Some(&inner) = matched.opens.last() {
			self.open = Some(inner);
		}
	}

	/// The modifier of `range` around `content`, which spans `content_span`. The node spans that
	/// and `delimiters`, the range's own delimiters beside the content. A spoiler's id is the one
	/// of [`Self::base`]'s block for its range, so every fragment of one range is one spoiler.
	fn modifier(
		&self,
		range: RangeId,
		content: Vec<SpannedInline<'data, S>>,
		content_span: S,
		delimiters: Option<&S>,
	) -> SpannedInline<'data, S> {
		let mut span = content_span.clone();
		if let Some(delimiters) = delimiters {
			span.merge(delimiters);
		}
		let mut modifier = Inline::modifier(
			self.ranges[range].kind,
			Spanned {
				value: content,
				span: content_span,
			},
		);
		if let Inline::Spoiler(spoiler) = &mut modifier {
			spoiler.id = self.base.nth(range);
		}
		Spanned {
			value: modifier,
			span,
		}
	}

	/// Add a finished piece to the innermost modifier being built, or to `out`, the sequence
	/// itself.
	fn push(&mut self, out: &mut Vec<SpannedInline<'data, S>>, node: SpannedInline<'data, S>) {
		let pieces = match self.frames.last_mut() {
			Some(frame) => &mut frame.content,
			None => out,
		};
		// what `flatten` would merge it into
		self.unflat |= pieces.last().is_some_and(|last| {
			match (last.value.modifier_kind(), node.value.modifier_kind()) {
				(Some(last), Some(kind)) => last == kind && kind.merges(),
				(None, None) => {
					matches!(last.value, Inline::Text(_)) && matches!(node.value, Inline::Text(_))
				}
				_ => false,
			}
		});
		pieces.push(node);
	}

	/// Finish the innermost modifier being built, which becomes a piece of whatever holds it.
	fn finish(&mut self, out: &mut Vec<SpannedInline<'data, S>>) {
		let Some(frame) = self.frames.pop() else {
			return;
		};
		let content = frame.content;
		let mut content_span = content[0].span.clone();
		content_span.merge(&content[content.len() - 1].span);
		let node = self.modifier(
			frame.range,
			content,
			content_span,
			frame.delimiters.as_ref(),
		);
		self.push(out, node);
	}

	/// Add `node`, a leaf, to the sequence being built, inside every range open where the read
	/// is: the modifiers already begun for them, and one begun here for each of the rest.
	fn leaf(&mut self, out: &mut Vec<SpannedInline<'data, S>>, node: SpannedInline<'data, S>) {
		// The modifiers being built are of ranges still open, so the innermost of them is around
		// every open range that has none yet.
		let begun = self
			.frames
			.last()
			.map_or(0, |frame| self.ranges[frame.range].depth);
		let first = self.frames.len();
		for range in self
			.ranges
			.ancestors(self.open)
			.take_while(|&range| self.ranges[range].depth > begun)
		{
			let delimiters = self
				.opened
				.iter()
				.rev()
				.find(|(opened, _)| *opened == range)
				.map(|(_, span)| span.clone());
			// what `flatten` would collapse into the modifier around it
			let kind = self.ranges[range].kind;
			self.unflat |= self
				.frames
				.iter()
				.any(|frame| self.ranges[frame.range].kind == kind);
			self.frames.push(Frame {
				range,
				// most hold a single piece, and are sized to
				content: Vec::with_capacity(1),
				delimiters,
			});
		}
		// found innermost first, and held outermost first
		self.frames[first..].reverse();
		self.push(out, node);
	}

	/// Build a sequence of inline content that is all of a scope, like link text.
	#[tracing::instrument(name = "rebuild_inlines", level = Level::TRACE, skip_all)]
	fn inlines(&mut self, seq: Vec<SpannedElement<'data, S>>) -> Vec<SpannedInline<'data, S>> {
		// With no range to wrap anything in, each piece stands as it is. Collected straight from
		// the sequence, they can take over its allocation.
		if self.ranges.is_empty() {
			return seq
				.into_iter()
				.filter_map(|piece| self.plain(piece))
				.collect();
		}
		let count = seq.len();
		self.wrapped(seq.into_iter(), count)
	}

	/// Build a piece of inline content that no range covers: itself, or what is left of a
	/// delimiter. [`None`] for a delimiter with nothing left.
	fn plain(&mut self, piece: SpannedElement<'data, S>) -> Option<SpannedInline<'data, S>> {
		let Spanned { value, span } = piece;
		let value = match value {
			Element::Delim(delim) => {
				let leftover = self.matches.take(&delim).leftover;
				if leftover == 0 {
					return None;
				}
				Inline::Text(delim.ch.run(leftover))
			}
			value => self.atom(value),
		};
		Some(Spanned { value, span })
	}

	/// Build a sequence of inline content from its `pieces`, of which there are `count`,
	/// wrapping each run of them that a range covers in that range's modifier.
	fn wrapped(
		&mut self,
		pieces: impl Iterator<Item = SpannedElement<'data, S>>,
		count: usize,
	) -> Vec<SpannedInline<'data, S>> {
		// a span that records nothing has nothing to take in
		let spans = size_of::<S>() > 0;
		self.opened.clear();
		self.unflat = false;
		let mut out = Vec::with_capacity(count);
		for Spanned { value, span } in pieces {
			let Element::Delim(delim) = value else {
				let node = Spanned {
					value: self.atom(value),
					span,
				};
				self.leaf(&mut out, node);
				continue;
			};

			let matched = self.matches.take(&delim);
			// innermost first, as the modifiers being built are from the last
			for &range in matched.closes {
				if let Some(frame) = self.frames.last_mut()
					&& frame.range == range
				{
					match &mut frame.delimiters {
						Some(delimiters) => delimiters.merge(&span),
						None if spans => frame.delimiters = Some(span.clone()),
						None => {}
					}
					self.finish(&mut out);
				}
			}
			self.close(matched);
			// leftover characters are a leaf, between what it closes and what it opens
			if matched.leftover > 0 {
				let text = Spanned {
					value: Inline::Text(delim.ch.run(matched.leftover)),
					span: span.clone(),
				};
				self.leaf(&mut out, text);
			}
			if spans {
				for &range in matched.opens {
					self.opened.push((range, span.clone()));
				}
			}
			self.open(matched);
		}

		// whatever is still open carries on past the sequence
		while !self.frames.is_empty() {
			self.finish(&mut out);
		}
		out
	}

	/// Build one piece of inline content that is not a delimiter.
	fn atom(&mut self, value: Element<'data, S>) -> Inline<'data, S> {
		match value {
			Element::Emoji(emoji) => Inline::Emoji(emoji),
			Element::Timestamp(timestamp) => Inline::Timestamp(timestamp),
			Element::Mention(mention) => Inline::Mention(mention),
			// link text is a scope of its own
			Element::Link(link) => {
				Inline::Link(Box::new(resolve_link(*link, self.allowed, self.ids)))
			}
			Element::Code(code) => Inline::Code(code),
			Element::CodeBlock(code_block) => Inline::CodeBlock(code_block),
			Element::Text(text) => Inline::Text(text),
			Element::Delim(_) => unreachable!("a delimiter is rebuilt from what it matched"),
		}
	}
}

/// Move past where a container closes, which is what `events` begin with: what the container
/// spans, and what its content does.
fn closed<S: Span>(events: &mut Rest<'_, S>) -> (S, S) {
	match events.next() {
		Some(Spanned {
			value: Event::Close { content },
			span,
		}) => (span, content),
		_ => unreachable!("a container closes after its content"),
	}
}

/// Resolve link text on its own: the scope around it reads the link as one atom.
fn resolve_link<'data, S: Span>(
	link: Link<S, Element<'data, S>>,
	allowed: SyntaxSet,
	ids: &mut Ids,
) -> Link<S, Inline<'data, S>> {
	Link {
		kind: link.kind,
		bracketed: link.bracketed,
		text: link.text.map(|text| Spanned {
			value: resolve_inline(text.value, allowed, ids),
			span: text.span,
		}),
		url: link.url,
		title: link.title,
	}
}

/// The first two passes for a scope of inline content: pair the delimiters in `nodes`.
fn paired<S: Span>(nodes: &[SpannedElement<'_, S>], allowed: SyntaxSet) -> (Matches, RangeTree) {
	let mut collect = Collect::new();
	collect.seq(nodes);
	// a scope of inline content holds no block syntax and detects no URL, so none of its
	// delimiters was a guess
	collect
		.pair(allowed, Unmatched::Text)
		.unwrap_or_else(|_| unreachable!("only a rejecting resolve fails"))
}

/// The first two passes for a message: pair the delimiters in `events`.
///
/// # Errors
/// As [`resolve`].
fn paired_events<S: Span>(
	events: &[SpannedEvent<'_, S>],
	allowed: SyntaxSet,
	unmatched: Unmatched,
) -> Result<(Matches, RangeTree), Vec<Offset>> {
	let mut collect = Collect::new();
	collect.events(events);
	collect.pair(allowed, unmatched)
}

/// Pair every [`Element::Delim`] in the events of a parsed scope of blocks, like a message, and
/// build the finished tree from them with the resulting ranges applied.
///
/// # Errors
/// With [`Unmatched::Reject`], the offsets of any delimiter runs that matched nothing and that
/// the parse could only guess were delimiters: openers that block syntax was recognized after,
/// whose lines are paragraphs -- `__# a` is not a heading -- and runs straight after a detected
/// URL, which belong to it -- `https://example.com/abc_` ends in its `_`. The caller must parse
/// again knowing they are not delimiters, as [`crate::parse`] does.
///
/// Spoilers take their ids from `ids`.
#[tracing::instrument(level = Level::TRACE, skip(events, ids), err(level = Level::TRACE, Debug))]
pub fn resolve<'data, S: Span>(
	events: Events<'data, S>,
	allowed: SyntaxSet,
	unmatched: Unmatched,
	ids: &mut Ids,
) -> Result<Vec<SpannedBlock<'data, S>>, Vec<Offset>> {
	let (matches, ranges) = paired_events(events.as_slice(), allowed, unmatched)?;
	let mut rebuild = Rebuild::new(&matches, &ranges, allowed, ids);
	let mut events = events.into_iter();
	let blocks = rebuild.blocks(&mut events);
	debug_assert!(events.as_slice().is_empty(), "every container closes");
	rebuild.matches.assert_finished();
	Ok(blocks)
}

/// [`resolve`] for a scope of inline content, like link text. It holds no block syntax, so no
/// opener in it goes unmatched, and this cannot fail.
#[must_use]
pub fn resolve_inline<'data, S: Span>(
	nodes: Vec<SpannedElement<'data, S>>,
	allowed: SyntaxSet,
	ids: &mut Ids,
) -> Vec<SpannedInline<'data, S>> {
	let (matches, ranges) = paired(&nodes, allowed);
	let mut rebuild = Rebuild::new(&matches, &ranges, allowed, ids);
	let mut inlines = rebuild.inlines(nodes);
	rebuild.matches.assert_finished();
	flatten(&mut inlines);
	inlines
}

/// The text a scope of inline content shows once resolved, like link text: what [`resolve_inline`]
/// leaves of its delimiters, and the text of everything else, in order.
///
/// Only the pairing decides that, so nothing is rebuilt to read it.
#[must_use]
pub fn resolved_text<S: Span>(nodes: &[SpannedElement<'_, S>], allowed: SyntaxSet) -> String {
	let (matches, _) = paired(nodes, allowed);
	let mut matches = matches.cursor();
	let mut text = String::new();
	for node in nodes {
		match &node.value {
			Element::Delim(delim) => text.push_str(&delim.ch.run(matches.take(delim).leftover)),
			Element::Text(content) | Element::Code(content) => text.push_str(content),
			element => text.push_str(&element.content()),
		}
	}
	matches.assert_finished();
	text
}

#[cfg(test)]
mod test {
	use pretty_assertions::assert_eq;

	use crate::{
		bold, code_block, heading, italic, link, list, list_item, node::Block, paragraph,
		spanned_vec, spoiler, test_utils::parsed, text,
	};

	#[test]
	fn asterisks_close_after_whitespace() {
		assert_eq!(parsed("**foo **"), spanned_vec![paragraph!(bold!("foo "))]);
		assert_eq!(parsed("*foo *"), spanned_vec![paragraph!(italic!("foo "))]);
		assert_eq!(parsed("** foo**"), spanned_vec![paragraph!(bold!(" foo"))]);
		assert_eq!(parsed("1 * 2 * 3"), spanned_vec![paragraph!("1 * 2 * 3")]);
	}

	/// The `**` before `bar` could close the italic, but a bold that can close later wins.
	#[test]
	fn an_italic_yields_to_a_bold() {
		assert_eq!(
			parsed("*foo **bar** baz*"),
			spanned_vec![paragraph!(italic!(
				text!("foo "),
				bold!("bar"),
				text!(" baz")
			))]
		);
		assert_eq!(
			parsed("***foo***"),
			spanned_vec![paragraph!(bold!(italic!("foo")))]
		);
	}

	#[test]
	fn delimiters_can_be_the_content() {
		assert_eq!(parsed("*_*"), spanned_vec![paragraph!(italic!("_"))]);
		assert_eq!(parsed("*__*"), spanned_vec![paragraph!(italic!("__"))]);
		assert_eq!(parsed("**"), spanned_vec![paragraph!("**")]);
	}

	#[test]
	fn underscores_between_word_characters_are_text() {
		assert_eq!(
			parsed("snake_case_name"),
			spanned_vec![paragraph!("snake_case_name")]
		);
		assert_eq!(
			parsed("_foo_bar_"),
			spanned_vec![paragraph!(italic!("foo_bar"))]
		);
		assert_eq!(
			parsed("foo_bar baz_"),
			spanned_vec![paragraph!("foo_bar baz_")]
		);
		assert_eq!(
			parsed("Endemic_(epidemiology) and _really_"),
			spanned_vec![paragraph!(
				text!("Endemic_(epidemiology) and "),
				italic!("really")
			)]
		);
		// punctuation after an underscore lets it close
		assert_eq!(
			parsed("_foo_(bar)"),
			spanned_vec![paragraph!(italic!("foo"), text!("(bar)"))]
		);
	}

	#[test]
	fn spoilers_cannot_hold_spoilers() {
		assert_eq!(
			parsed("||a ||b|| c||"),
			spanned_vec![paragraph!(
				spoiler!(id = 0; "a "),
				text!("b"),
				spoiler!(id = 1; " c")
			)]
		);
	}

	/// Only link text bounds a range: code is crossed, and its delimiters are its own.
	#[test]
	fn ranges_cross_code_but_not_link_text() {
		assert_eq!(
			parsed("*a ```x*y``` b*"),
			spanned_vec![paragraph!(italic!(
				text!("a "),
				code_block!("x*y"),
				text!(" b")
			))]
		);
		assert_eq!(
			parsed("*a [b*](https://example.com/)"),
			spanned_vec![paragraph!(
				text!("*a "),
				link!("https://example.com/", [text!("b*")])
			)]
		);
	}

	/// An opener with nothing to close it does not get to start block syntax.
	#[test]
	fn an_unmatched_opener_leaves_block_syntax_alone() {
		assert_eq!(parsed("__# a"), spanned_vec![paragraph!("__# a")]);
		assert_eq!(
			parsed("*1. a\nb"),
			spanned_vec![paragraph!("*1. a"), paragraph!("b")]
		);
		// a closer after a line ending still closes, so this one is matched
		assert_eq!(
			parsed("*1. a\n*b"),
			spanned_vec![
				list!(1: [list_item!(paragraph!(italic!("a")))]),
				paragraph!("b")
			]
		);
	}

	/// A modifier never holds a block: it goes inside each block it covers.
	#[test]
	fn a_modifier_splits_into_the_blocks_it_covers() {
		assert_eq!(
			parsed("*1. foo\n2. bar*"),
			spanned_vec![list!(1: [
				list_item!(paragraph!(italic!("foo"))),
				list_item!(paragraph!(italic!("bar")))
			])]
		);
		assert_eq!(
			parsed("||1. foo\n2. bar||"),
			spanned_vec![list!(1: [
				list_item!(paragraph!(spoiler!(id = 0; "foo"))),
				list_item!(paragraph!(spoiler!(id = 0; "bar")))
			])]
		);
		// the blank line between paragraphs stays uncovered
		assert_eq!(
			parsed("||a\n\nb||"),
			spanned_vec![
				paragraph!(spoiler!(id = 0; "a")),
				Block::Empty,
				paragraph!(spoiler!(id = 0; "b"))
			]
		);
	}

	/// Split into blocks, nested modifiers keep their order.
	#[test]
	fn a_split_modifier_keeps_its_nesting() {
		assert_eq!(
			parsed("||**a\n- b**||"),
			spanned_vec![
				paragraph!(spoiler!(id = 1; bold!("a"))),
				list!(-[list_item!(paragraph!(spoiler!(id = 1; bold!("b"))))])
			]
		);
	}

	/// Leftover delimiters between blocks get a paragraph, with the modifier inside it.
	#[test]
	fn leftover_delimiters_among_blocks_are_wrapped_inside_their_paragraph() {
		assert_eq!(
			parsed("*a\n___\nb*"),
			spanned_vec![
				paragraph!(italic!("a")),
				paragraph!(italic!("___")),
				paragraph!(italic!("b"))
			]
		);
	}

	/// A spoiler ending partway through a list is split into its items, as fragments of one
	/// spoiler that share an id.
	#[test]
	fn a_split_spoiler_shares_its_id() {
		assert_eq!(
			parsed("||1. foo\n2. ba||r\n||c||"),
			spanned_vec![
				list!(1: [
					list_item!(paragraph!(spoiler!(id = 0; "foo"))),
					list_item![paragraph!(spoiler!(id = 0; "ba"), text!("r"))]
				]),
				paragraph!(spoiler!(id = 1; "c"))
			]
		);
	}

	/// A range covers whatever lies between its delimiters, whichever container it sits in.
	#[test]
	fn a_modifier_crosses_containers() {
		assert_eq!(
			parsed("||\n- a\n- b||"),
			spanned_vec![list!(-[
				list_item!(paragraph!(spoiler!("a"))),
				list_item!(paragraph!(spoiler!("b")))
			])]
		);
		assert_eq!(
			parsed("*a\n> b\n> c*"),
			spanned_vec![
				paragraph!(italic!("a")),
				Block::Quote(spanned_vec![
					paragraph!(italic!("b")),
					paragraph!(italic!("c"))
				])
			]
		);
		assert_eq!(
			parsed("> *- a\n> - b*"),
			spanned_vec![Block::Quote(spanned_vec![list!(-[
				list_item!(paragraph!(italic!("a"))),
				list_item!(paragraph!(italic!("b")))
			])])]
		);
		assert_eq!(
			parsed("*>>> a\nb*"),
			spanned_vec![Block::Quote(spanned_vec![
				paragraph!(italic!("a")),
				paragraph!(italic!("b"))
			])]
		);
		assert_eq!(
			parsed("**# h\nb**"),
			spanned_vec![heading!(1, [bold!("h")]), paragraph!(bold!("b"))]
		);
		assert_eq!(
			parsed("- *a\n- b*"),
			spanned_vec![list!(-[
				list_item!(paragraph!(italic!("a"))),
				list_item!(paragraph!(italic!("b")))
			])]
		);
	}

	/// A range ending partway through a block wraps only the part it covers.
	#[test]
	fn a_modifier_ending_mid_block_splits() {
		assert_eq!(
			parsed("*a\nb* c"),
			spanned_vec![
				paragraph!(italic!("a")),
				paragraph!(italic!("b"), text!(" c"))
			]
		);
	}

	/// The inline rules for a modifier's content hold when it spans blocks too.
	#[test]
	fn a_block_spanning_modifier_keeps_its_inline_rules() {
		assert_eq!(
			parsed("*foo **bar**\n- x*"),
			spanned_vec![
				paragraph!(italic!(text!("foo "), bold!("bar"))),
				list!(-[list_item!(paragraph!(italic!("x")))])
			]
		);
		assert_eq!(
			parsed("_foo_bar\n- x_"),
			spanned_vec![
				paragraph!(italic!("foo_bar")),
				list!(-[list_item!(paragraph!(italic!("x")))])
			]
		);
	}

	/// A blank line is never wrapped, so a pair of runs with only blank lines between them would
	/// make a range that wraps nothing; they stay text.
	#[test]
	fn a_modifier_cannot_hold_only_a_blank_line() {
		assert_eq!(
			parsed("**\n\n**"),
			spanned_vec![paragraph!("**"), Block::Empty, paragraph!("**")]
		);
		assert_eq!(
			parsed("||\n\n||"),
			spanned_vec![paragraph!("||"), Block::Empty, paragraph!("||")]
		);
	}

	/// A run followed by whitespace closes rather than opening, even when something later could
	/// close it: what it opened would begin with that whitespace.
	#[test]
	fn a_run_before_whitespace_closes() {
		assert_eq!(
			parsed("**a\n\nb *c.***\n\n# ***d***"),
			spanned_vec![
				paragraph!(bold!("a")),
				Block::Empty,
				paragraph!(bold!(text!("b "), italic!("c."))),
				Block::Empty,
				heading!(1, [bold!(italic!("d"))])
			]
		);
	}
}
