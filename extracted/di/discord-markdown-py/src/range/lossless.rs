//! Building the lossless tree of [`crate::lossless`] from a parse, with the same pairing as
//! [`super::resolve`] but none of its normalization.

use crate::{
	lossless::{Child, Node, NodeKind, Side, Token, TokenKind},
	node::{Container, Element, Elements, Event, Events, Id, Ids, SpannedElement, SpannedEvent},
	span::{LosslessSpan, Span, Spanned, TrackedSpan},
	syntax::SyntaxSet,
};

use super::{
	Unmatched,
	delim::Offset,
	pair::{MatchCursor, Matches, RangeId, RangeTree},
	paired, paired_events,
};

/// The events of a message from where a read of them has reached.
type Rest<'data> = std::vec::IntoIter<SpannedEvent<'data, LosslessSpan>>;

/// The text a parse ran over, and where it starts.
#[derive(Debug, Clone, Copy)]
pub struct Source<'data> {
	pub text: &'data str,
	pub start: usize,
}

impl<'data> Source<'data> {
	fn slice(self, start: usize, end: usize) -> &'data str {
		&self.text[start - self.start..end - self.start]
	}

	fn token(self, kind: TokenKind, start: usize, end: usize) -> Child<'data> {
		Child::Token(Token {
			kind,
			text: self.slice(start, end),
			span: TrackedSpan::new(start, end),
		})
	}

	/// The syntax the parser recorded in `span`.
	fn syntax(self, span: &LosslessSpan) -> impl Iterator<Item = Child<'data>> {
		span.syntax
			.iter()
			.map(move |token| self.token(token.kind, token.start, token.end))
	}

	/// A node spanning `span`, of `children` and the syntax recorded alongside them, in any order.
	///
	/// Every byte of `span` should be one of them. Should the parser have consumed something it did
	/// not record, it becomes a text token, so the tree still writes back exactly.
	fn node(
		self,
		kind: NodeKind<'data>,
		span: TrackedSpan,
		mut children: Vec<Child<'data>>,
	) -> Node<'data> {
		children.sort_by_key(|child| child.span().start);

		let mut covered = Vec::with_capacity(children.len());
		let mut at = span.start;
		for child in children {
			let child_span = child.span();
			debug_assert!(
				child_span.start >= at,
				"{child:?} overlaps what precedes it in {kind:?}"
			);
			if child_span.start > at {
				debug_assert!(
					false,
					"unrecorded syntax {:?} in {kind:?}",
					self.slice(at, child_span.start)
				);
				covered.push(self.token(TokenKind::Text, at, child_span.start));
			}
			at = child_span.end;
			covered.push(child);
		}
		if span.end > at {
			debug_assert!(
				false,
				"unrecorded syntax {:?} in {kind:?}",
				self.slice(at, span.end)
			);
			covered.push(self.token(TokenKind::Text, at, span.end));
		}

		Node {
			kind,
			span,
			children: covered,
		}
	}
}

fn tracked(span: &LosslessSpan) -> TrackedSpan {
	TrackedSpan::new(span.start, span.end)
}

/// The span from the first of `children` to the last.
fn cover(children: &[Child<'_>]) -> TrackedSpan {
	let mut span = children[0].span().clone();
	span.merge(children[children.len() - 1].span());
	span
}

/// A piece of content, with the ranges to wrap it in, innermost first.
type Item<'data> = (Child<'data>, Vec<RangeId>);

struct Builder<'a, 'data> {
	matches: MatchCursor<'a>,
	ranges: &'a RangeTree,
	allowed: SyntaxSet,
	/// The id of range zero; range `n` has its `n`th.
	base: Id,
	ids: &'a mut Ids,
	source: Source<'data>,
	/// The innermost range open where the walk is.
	open: Option<RangeId>,
}

impl<'a, 'data> Builder<'a, 'data> {
	fn new(
		matches: &'a Matches,
		ranges: &'a RangeTree,
		allowed: SyntaxSet,
		ids: &'a mut Ids,
		source: Source<'data>,
	) -> Self {
		let base = ids.reserve(ranges.len());
		Self {
			matches: matches.cursor(),
			ranges,
			allowed,
			base,
			ids,
			source,
			open: None,
		}
	}

	/// The ranges wrapped around a piece whose innermost is `wrap`, innermost first.
	fn around(&self, wrap: Option<RangeId>) -> Vec<RangeId> {
		self.ranges.ancestors(wrap).collect()
	}

	/// Build the blocks that `events` begin with, up to where the container holding them closes
	/// or the events end.
	fn blocks(&mut self, events: &mut Rest<'data>) -> Vec<Child<'data>> {
		let mut blocks = Vec::new();
		while events
			.as_slice()
			.first()
			.is_some_and(|event| !matches!(event.value, Event::Close { .. }))
		{
			let Some(event) = events.next() else {
				break;
			};
			self.block(event, events, &mut blocks);
		}
		blocks
	}

	/// Move past where a container closes, which is what `events` begin with, adding the syntax
	/// recorded for the container and for its content to `children`. Returns what the container
	/// spans.
	fn close(&self, events: &mut Rest<'data>, children: &mut Vec<Child<'data>>) -> LosslessSpan {
		match events.next() {
			Some(Spanned {
				value: Event::Close { content },
				span,
			}) => {
				children.extend(self.source.syntax(&content));
				children.extend(self.source.syntax(&span));
				span
			}
			_ => unreachable!("a container closes after its content"),
		}
	}

	/// Build the block that `event` begins, with the rest of it from `events`, into `out`.
	fn block(
		&mut self,
		event: SpannedEvent<'data, LosslessSpan>,
		events: &mut Rest<'data>,
		out: &mut Vec<Child<'data>>,
	) {
		let source = self.source;
		let Spanned { value, span } = event;
		let (container, len) = match value {
			Event::Open { container, len } => (container, len),
			Event::Empty => {
				let children = source.syntax(&span).collect();
				let node = source.node(NodeKind::Empty, tracked(&span), children);
				out.push(Child::Node(node));
				return;
			}
			// Inline content among blocks: delimiters, spent or not, before a block or alone on
			// their line. The delimiters stay among the blocks, with the line ending after them;
			// leftover characters get a paragraph, with the ranges around them inside.
			Event::Piece(value) => {
				out.extend(source.syntax(&span));
				let mut pending = Vec::new();
				for (child, around) in self.inline_items(Spanned { value, span }) {
					if matches!(child, Child::Token(_)) {
						self.flush_paragraph(&mut pending, out);
						out.push(child);
					} else {
						pending.push((child, around));
					}
				}
				self.flush_paragraph(&mut pending, out);
				return;
			}
			Event::Close { .. } => unreachable!("a container closes after its content"),
		};

		let (kind, mut children) = match container {
			Container::Paragraph => (NodeKind::Paragraph, self.inlines(events, len)),
			Container::Heading { level } => {
				(NodeKind::Heading { level }, self.inlines(events, len))
			}
			Container::Subtext => (NodeKind::Subtext, self.inlines(events, len)),
			Container::Quote(kind) => (NodeKind::Quote(kind), self.blocks(events)),
			Container::List(kind) => {
				let mut items = Vec::new();
				while events
					.as_slice()
					.first()
					.is_some_and(|event| matches!(event.value, Event::Open { .. }))
				{
					events.next();
					let mut content = self.blocks(events);
					self.close(events, &mut content);
					let span = content.iter().map(Child::span).fold(
						content[0].span().clone(),
						|mut span, child| {
							span.merge(child);
							span
						},
					);
					items.push(Child::Node(source.node(NodeKind::ListItem, span, content)));
				}
				(NodeKind::List(kind), items)
			}
			Container::Item => unreachable!("an item is read by its list"),
		};
		// with the syntax around the content: for a list, the line prefixes before later items
		let span = self.close(events, &mut children);
		out.push(Child::Node(source.node(kind, tracked(&span), children)));
	}

	fn flush_paragraph(&self, pending: &mut Vec<Item<'data>>, out: &mut Vec<Child<'data>>) {
		if pending.is_empty() {
			return;
		}
		let children = self.wrap(std::mem::take(pending));
		let span = cover(&children);
		out.push(Child::Node(self.source.node(
			NodeKind::Paragraph,
			span,
			children,
		)));
	}

	/// Build the content of a container of inline content that `events` begin with, which is
	/// `len` events to where it closes, wrapping it in the ranges that cover it.
	fn inlines(&mut self, events: &mut Rest<'data>, len: usize) -> Vec<Child<'data>> {
		// everything before where it closes is a piece
		let pieces = events
			.by_ref()
			.take(len - 1)
			.map(|event| match event.value {
				Event::Piece(piece) => Spanned {
					value: piece,
					span: event.span,
				},
				_ => unreachable!("a container of inline content holds pieces of it"),
			});
		self.pieces(pieces)
	}

	/// Build a sequence of inline content from its pieces, wrapping it in the ranges that cover
	/// it.
	fn pieces(
		&mut self,
		pieces: impl Iterator<Item = SpannedElement<'data, LosslessSpan>>,
	) -> Vec<Child<'data>> {
		let mut items = Vec::new();
		for piece in pieces {
			items.extend(self.inline_items(piece));
		}
		self.wrap(items)
	}

	/// One piece of inline content, with the ranges around each part of it: those open where the
	/// walk is, which it moves past the piece. A delimiter run is split into what it closes, its
	/// leftover text and what it opens, each in its own ranges.
	fn inline_items(&mut self, piece: SpannedElement<'data, LosslessSpan>) -> Vec<Item<'data>> {
		let source = self.source;
		let Spanned { value, span } = piece;
		let Element::Delim(delim) = value else {
			return vec![(self.leaf(value, &span), self.around(self.open))];
		};

		let matched = self.matches.take(&delim);
		let (ranges, base) = (self.ranges, self.base);
		let mut items = Vec::new();
		let mut at = span.start;
		let delimiter = |range: RangeId, side, at: &mut usize| {
			let end = *at + ranges[range].chars;
			let kind = TokenKind::Delimiter {
				kind: ranges[range].kind,
				id: base.nth(range),
				side,
			};
			let token = source.token(kind, *at, end);
			*at = end;
			(token, ranges.ancestors(Some(range)).collect())
		};
		for &range in matched.closes {
			items.push(delimiter(range, Side::Close, &mut at));
		}
		if let Some(&outer) = matched.closes.last() {
			self.open = ranges[outer].parent;
		}
		// leftover characters sit between what it closes and what it opens
		if matched.leftover > 0 {
			let end = at + matched.leftover;
			let text = source.slice(at, end);
			let node = Node {
				kind: NodeKind::Text(text.into()),
				span: TrackedSpan::new(at, end),
				children: vec![source.token(TokenKind::Text, at, end)],
			};
			at = end;
			items.push((Child::Node(node), self.around(self.open)));
		}
		for &range in matched.opens {
			items.push(delimiter(range, Side::Open, &mut at));
		}
		if let Some(&inner) = matched.opens.last() {
			self.open = Some(inner);
		}
		debug_assert_eq!(at, span.start + delim.len, "a run is spent exactly");
		items
	}

	/// An inline element other than a delimiter, of the syntax its parser recorded and, for a link,
	/// its text.
	fn leaf(&mut self, value: Element<'data, LosslessSpan>, span: &LosslessSpan) -> Child<'data> {
		let mut children: Vec<_> = self.source.syntax(span).collect();
		let kind = match value {
			Element::Text(text) => NodeKind::Text(text),
			Element::Code(code) => NodeKind::Code(code),
			Element::CodeBlock(code_block) => NodeKind::CodeBlock(code_block),
			Element::Emoji(emoji) => NodeKind::Emoji(emoji),
			Element::Mention(mention) => NodeKind::Mention(mention),
			Element::Timestamp(timestamp) => NodeKind::Timestamp(timestamp),
			Element::Link(link) => {
				let link = *link;
				// link text is a scope of its own
				if let Some(text) = link.text {
					children.extend(resolve_inline(text, self.allowed, self.ids, self.source));
				}
				NodeKind::Link {
					kind: link.kind,
					bracketed: link.bracketed,
					url: link.url,
					title: link.title,
				}
			}
			Element::Delim(_) => unreachable!("a delimiter is built from what it matched"),
		};
		Child::Node(self.source.node(kind, tracked(span), children))
	}

	/// Wrap each run of `items` sharing their outermost range in that range's node, as
	/// [`super::wrap`] does. Each node spans exactly its content, its delimiters among it.
	fn wrap(&self, items: Vec<Item<'data>>) -> Vec<Child<'data>> {
		let mut out = Vec::with_capacity(items.len());
		let mut items = items.into_iter().peekable();

		while let Some((child, mut apply)) = items.next() {
			let Some(range) = apply.pop() else {
				out.push(child);
				continue;
			};

			let mut run = vec![(child, apply)];
			while let Some((child, mut apply)) =
				items.next_if(|(_, apply)| apply.last() == Some(&range))
			{
				apply.pop();
				run.push((child, apply));
			}

			let children = self.wrap(run);
			out.push(Child::Node(Node {
				kind: NodeKind::Modifier {
					kind: self.ranges[range].kind,
					id: self.base.nth(range),
				},
				span: cover(&children),
				children,
			}));
		}

		out
	}
}

/// Build the lossless tree of a parsed scope of inline content, like link text.
fn resolve_inline<'data>(
	nodes: Elements<'data, LosslessSpan>,
	allowed: SyntaxSet,
	ids: &mut Ids,
	source: Source<'data>,
) -> Vec<Child<'data>> {
	let (matches, ranges) = paired(&nodes.value, allowed);
	let mut builder = Builder::new(&matches, &ranges, allowed, ids, source);
	let mut children = builder.pieces(nodes.value.into_iter());
	builder.matches.assert_finished();
	children.extend(source.syntax(&nodes.span));
	children
}

/// Build the lossless tree of a parsed message from `source`, of which `events` are what the parse
/// wrote and `span` what they span, pairing its delimiters as [`super::resolve`] does.
///
/// # Errors
/// As [`super::resolve`].
pub fn resolve<'data>(
	events: Events<'data, LosslessSpan>,
	span: &LosslessSpan,
	source: Source<'data>,
	allowed: SyntaxSet,
	unmatched: Unmatched,
	ids: &mut Ids,
) -> Result<Node<'data>, Vec<Offset>> {
	let (matches, ranges) = paired_events(events.as_slice(), allowed, unmatched)?;
	let mut builder = Builder::new(&matches, &ranges, allowed, ids, source);
	let mut events = events.into_iter();
	let mut children: Vec<_> = source.syntax(span).collect();
	children.extend(builder.blocks(&mut events));
	debug_assert!(events.as_slice().is_empty(), "every container closes");
	builder.matches.assert_finished();
	let span = TrackedSpan::new(source.start, source.start + source.text.len());
	Ok(source.node(NodeKind::Document, span, children))
}
