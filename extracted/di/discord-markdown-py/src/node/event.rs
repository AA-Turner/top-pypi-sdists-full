//! What the parse writes: the content of a message as a flat run of [`Event`]s, in document order.
//!
//! The block parsers write what they find here instead of handing back a tree of it. Nothing is
//! built until the whole message is written: [`crate::range::resolve`] then pairs the delimiters
//! in one read of the events and builds the finished tree in another.

use std::borrow::Cow;

use derive_where::derive_where;

use crate::{
	Input,
	context::fuel::OutOfFuel,
	error::{Fail, PResult},
	lossless::QuoteKind,
	span::{Span, Spanned},
};

use super::{Element, SpannedElement, block::list};

/// A block that holds content: the events between where it opens and where it closes.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Container {
	/// Holds pieces of inline content.
	Paragraph,
	/// Holds pieces of inline content.
	Heading { level: u8 },
	/// Holds pieces of inline content.
	Subtext,
	/// Holds blocks.
	Quote(QuoteKind),
	/// Holds [`Container::Item`]s.
	List(list::Type),
	/// One item of a list, which holds blocks.
	Item,
}

/// One thing the parse wrote.
#[derive_where(Debug, Clone, PartialEq, Eq)]
pub enum Event<'data, S: Span> {
	/// A piece of inline content. Among blocks, rather than in a container of inline content, it
	/// is a delimiter run: one before block syntax, or alone on its line.
	Piece(Element<'data, S>),
	/// A blank line.
	Empty,
	/// A container begins. Its content follows, up to its [`Event::Close`], which is `len` events
	/// on from this one.
	Open { container: Container, len: usize },
	/// The innermost open container ends. The event is spanned as the container is, and
	/// `content` spans what it holds.
	Close { content: S },
}

/// An [`Event`] with its span.
pub type SpannedEvent<'data, S> = Spanned<Event<'data, S>, S>;

/// Where a container opened among some [`Events`]; see [`Events::open`].
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Opened(usize);

/// The events of a parse so far.
#[derive_where(Debug, Clone, PartialEq, Eq, Default)]
pub struct Events<'data, S: Span>(Vec<SpannedEvent<'data, S>>);

impl<'data, S: Span> Events<'data, S> {
	/// No events, with room for what `input` is likely to write.
	#[must_use]
	pub fn for_input(input: &Input) -> Self {
		// Prose is an event or two for every few dozen bytes, and markup a few times that. Past
		// what a message holds, the events grow as they are written.
		Self(Vec::with_capacity((input.len() / 8 + 8).min(512)))
	}

	#[must_use]
	pub fn len(&self) -> usize {
		self.0.len()
	}

	#[must_use]
	pub fn is_empty(&self) -> bool {
		self.0.is_empty()
	}

	#[must_use]
	pub fn as_slice(&self) -> &[SpannedEvent<'data, S>] {
		&self.0
	}

	/// Write `event`.
	pub fn push(&mut self, event: Event<'data, S>, span: S) {
		self.0.push(Spanned { value: event, span });
	}

	/// Write a piece of inline content.
	pub fn piece(&mut self, piece: SpannedElement<'data, S>) {
		self.push(Event::Piece(piece.value), piece.span);
	}

	/// Begin `container`: whatever is written from here to its [`Self::close`] is its content.
	pub fn open(&mut self, container: Container) -> Opened {
		let opened = Opened(self.0.len());
		self.push(Event::Open { container, len: 0 }, S::default());
		opened
	}

	/// Say what the container that `opened` is, once more of it has been read: a list is only
	/// known for ordered by its first item.
	///
	/// # Panics
	/// If `opened` is not from [`Self::open`] on these events.
	pub fn retype(&mut self, opened: Opened, container: Container) {
		let Event::Open { container: was, .. } = &mut self.0[opened.0].value else {
			unreachable!("a container was opened there");
		};
		*was = container;
	}

	/// End the container that `opened`, which spans `span` and whose content spans `content`.
	///
	/// # Panics
	/// If `opened` is not from [`Self::open`] on these events.
	pub fn close(&mut self, opened: Opened, span: S, content: S) {
		let close = self.0.len();
		let Event::Open { len, .. } = &mut self.0[opened.0].value else {
			unreachable!("a container was opened there");
		};
		*len = close - opened.0;
		self.push(Event::Close { content }, span);
	}

	/// Run `parser`, restoring the input and dropping what it wrote if it does not match. Running
	/// out of fuel is not a mismatch: it ends the whole parse, so it is passed on.
	///
	/// # Errors
	/// If `parser` runs out of fuel.
	pub fn attempt<T>(
		&mut self,
		input: &mut Input<'data>,
		parser: impl FnOnce(&mut Input<'data>, &mut Self) -> PResult<T>,
	) -> Result<Option<T>, OutOfFuel> {
		let saved = *input;
		let written = self.0.len();
		match parser(input, self) {
			Ok(output) => Ok(Some(output)),
			Err(Fail::NoMatch) => {
				*input = saved;
				self.0.truncate(written);
				Ok(None)
			}
			Err(Fail::OutOfFuel) => Err(OutOfFuel),
		}
	}
}

impl<'data, S: Span> IntoIterator for Events<'data, S> {
	type Item = SpannedEvent<'data, S>;
	type IntoIter = std::vec::IntoIter<SpannedEvent<'data, S>>;

	fn into_iter(self) -> Self::IntoIter {
		self.0.into_iter()
	}
}

/// How many events `events` begins with before the container holding them closes, or they end,
/// counting each container among them, with its content, as one.
#[must_use]
pub fn children<S: Span>(events: &[SpannedEvent<'_, S>]) -> usize {
	let mut count = 0;
	let mut at = 0;
	while let Some(event) = events.get(at) {
		at += match event.value {
			Event::Close { .. } => break,
			Event::Open { len, .. } => len + 1,
			Event::Piece(_) | Event::Empty => 1,
		};
		count += 1;
	}
	count
}

/// Where an inline loop puts the pieces it reads: a sequence of its own, or the events of the
/// message around it.
pub trait Pieces<'data, S: Span> {
	/// How many pieces and other things it holds, which only ever grows by one for each piece
	/// pushed.
	fn len(&self) -> usize;

	/// Whether it holds nothing.
	fn is_empty(&self) -> bool {
		self.len() == 0
	}

	/// The last piece, if it is text, with its span.
	fn last_text(&mut self) -> Option<(&mut Cow<'data, str>, &mut S)>;

	/// Add a piece after the rest.
	fn push_piece(&mut self, piece: SpannedElement<'data, S>);
}

impl<'data, S: Span> Pieces<'data, S> for Vec<SpannedElement<'data, S>> {
	fn len(&self) -> usize {
		self.len()
	}

	fn last_text(&mut self) -> Option<(&mut Cow<'data, str>, &mut S)> {
		match self.last_mut() {
			Some(Spanned {
				value: Element::Text(text),
				span,
			}) => Some((text, span)),
			_ => None,
		}
	}

	fn push_piece(&mut self, piece: SpannedElement<'data, S>) {
		self.push(piece);
	}
}

impl<'data, S: Span> Pieces<'data, S> for Events<'data, S> {
	fn len(&self) -> usize {
		self.0.len()
	}

	fn last_text(&mut self) -> Option<(&mut Cow<'data, str>, &mut S)> {
		match self.0.last_mut() {
			Some(Spanned {
				value: Event::Piece(Element::Text(text)),
				span,
			}) => Some((text, span)),
			_ => None,
		}
	}

	fn push_piece(&mut self, piece: SpannedElement<'data, S>) {
		self.piece(piece);
	}
}

#[cfg(test)]
mod test {
	use super::{Container, Event, Events, children};
	use crate::{
		Input,
		context::Context,
		error::Fail,
		node::{Element, block::block},
		test_utils::run_events,
	};

	/// The kind of each event, with how far on a container closes.
	fn shape(events: &Events<'_, ()>) -> Vec<String> {
		events
			.as_slice()
			.iter()
			.map(|event| match &event.value {
				Event::Piece(Element::Delim(_)) => "delim".to_owned(),
				Event::Piece(_) => "piece".to_owned(),
				Event::Empty => "empty".to_owned(),
				Event::Open { container, len } => format!("{container:?}+{len}"),
				Event::Close { .. } => "close".to_owned(),
			})
			.collect()
	}

	/// A message is written flat: each container opens, holds what follows, and closes, and
	/// knows how far on that is.
	#[test]
	fn blocks_are_written_in_document_order() {
		let (rest, events) = run_events::<(), _>("# a\n\n- b\n  c\n> *d", |input, events| {
			block(input, &Context::default(), events)
		})
		.expect("unable to parse");
		assert_eq!(rest, "");
		assert_eq!(
			shape(&events),
			[
				"Heading { level: 1 }+2",
				"piece",
				"close",
				"List(Unordered)+9",
				"Item+7",
				"Paragraph+2",
				"piece",
				"close",
				"Paragraph+2",
				"piece",
				"close",
				"close",
				"close",
				"Quote(Line)+5",
				"Paragraph+3",
				"delim",
				"piece",
				"close",
				"close",
			]
		);
		// a container counts as one, whatever it holds
		assert_eq!(children(events.as_slice()), 3);
		assert_eq!(children(&events.as_slice()[4..]), 1);
		assert_eq!(children(&events.as_slice()[5..]), 2);
		assert_eq!(children(&events.as_slice()[11..]), 0);
	}

	/// A parser that does not match leaves the input where it was and the events as they were,
	/// whatever it wrote before it gave up.
	#[test]
	fn a_failed_attempt_writes_nothing() {
		let mut input = Input::from("a");
		let mut events = Events::<()>::default();
		let kept = events.open(Container::Subtext);

		let attempt = events.attempt(&mut input, |input, events| {
			let opened = events.open(Container::Paragraph);
			events.piece(crate::span::Spanned {
				value: Element::Text(input.rest().into()),
				span: (),
			});
			events.close(opened, (), ());
			Err::<(), _>(Fail::NoMatch)
		});
		assert_eq!(attempt, Ok(None));
		assert_eq!(input, "a");
		assert_eq!(shape(&events), ["Subtext+0"]);

		events.close(kept, (), ());
		assert_eq!(shape(&events), ["Subtext+1", "close"]);
	}

	/// A delimiter that opens before block syntax is written before the block it opens, and one
	/// that turns out not to leaves the line a paragraph: the list it tried is dropped again.
	#[test]
	fn an_opener_is_written_before_its_block() {
		let written = |s| {
			let (_, events) =
				run_events::<(), _>(s, |input, events| block(input, &Context::default(), events))
					.expect("unable to parse");
			shape(&events)
		};
		assert_eq!(
			written("*- a*"),
			[
				"delim",
				"List(Unordered)+7",
				"Item+5",
				"Paragraph+3",
				"piece",
				"delim",
				"close",
				"close",
				"close"
			]
		);
		// nothing after it to close it, so it is not read as an opener at all
		assert_eq!(written("*- a"), ["Paragraph+3", "delim", "piece", "close"]);
	}
}
