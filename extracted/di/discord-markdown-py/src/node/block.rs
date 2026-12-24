//! Blocks: the [`Block`] nodes of the finished tree, and the parsers for block markdown content.

use derive_where::derive_where;

use crate::{
	Input,
	context::Context,
	error::PResult,
	lossless::TokenKind,
	range::delim,
	scope::Scope,
	span::{InputExt, Span, Syntax, Trace},
};

pub use self::{heading::Heading, list::List, subtext::Subtext};

use tracing::Level;

use super::{Blocks, Container, Element, Event, Events, Inline, Inlines, inline};

/// Markdown headings.
///
/// For example:
///
/// ```md
/// # Hello world!
/// ```
pub mod heading;

/// Markdown lists.
///
/// For example:
///
/// ```md
/// - Hello world!
/// ```
pub mod list;

/// Markdown quotes.
///
/// For example:
///
/// ```md
/// > Hello world!
/// ```
pub mod quote;

/// Markdown subtext content.
///
/// For example
///
/// ```md
/// -# Hello world!
/// ```
pub mod subtext;

/// A block of the finished tree. Its inline content is in [`Inline`]s, so no modifier can hold a
/// block: one covering several blocks is split into a fragment inside each.
#[derive_where(Debug, Clone, PartialEq, Eq)]
#[cfg_attr(
	feature = "serde",
	derive(serde::Serialize, serde::Deserialize),
	serde(tag = "type", content = "value", rename_all = "snake_case", bound = "")
)]
pub enum Block<'data, S: Span> {
	Heading(Heading<S, Inline<'data, S>>),
	List(List<S, Block<'data, S>>),
	Paragraph(Inlines<'data, S>),
	Quote(Blocks<'data, S>),
	Subtext(Subtext<S, Inline<'data, S>>),
	/// New line.
	Empty,
}

impl<'data, S: Span> Block<'data, S> {
	/// The blocks this block holds directly: those of a quote or of each list item.
	pub fn blocks(&self) -> impl Iterator<Item = &Block<'data, S>> {
		let (content, items) = match self {
			Self::Quote(content) => (Some(content), &[][..]),
			Self::List(List { items, .. }) => (None, items.value.as_slice()),
			_ => (None, &[][..]),
		};
		content
			.into_iter()
			.chain(items.iter().map(|item| &item.content))
			.flat_map(|content| content.iter().map(|block| &block.value))
	}

	/// The inline content this block holds directly: that of a paragraph, heading or subtext.
	pub fn inlines(&self) -> impl Iterator<Item = &Inline<'data, S>> {
		let content = match self {
			Self::Paragraph(content)
			| Self::Heading(Heading { content, .. })
			| Self::Subtext(Subtext { content }) => Some(content),
			_ => None,
		};
		content
			.into_iter()
			.flat_map(|content| content.iter().map(|inline| &inline.value))
	}

	/// Text content of this block and everything in it.
	#[must_use]
	pub fn content(&self) -> String {
		let mut content: String = self.blocks().map(Block::content).collect();
		content.extend(self.inlines().map(Inline::content));
		content
	}
}

/// Parse a line of inline content, ending at `context`'s terminal sequence, writing its pieces to
/// `events`. The caller opens the container they belong to, and closes it with the span of the
/// content, which this returns.
fn inline_block<'data, S: Span>(
	input: &mut Input<'data>,
	context: &Context,
	events: &mut Events<'data, S>,
) -> PResult<S> {
	let mut line = inline::inline_into::<S, _>(input, context, events)?;
	let line_ending = input.token::<S, _>(TokenKind::LineEnding, |input| {
		context.scope.terminal_sequence(input)
	})?;
	line.attach(line_ending);
	Ok(line)
}

/// Parse a line of block content, writing it to `events`: one block, or a delimiter run opening
/// before a block rule, as in `*1. foo`, and then that block.
fn line<'data, S: Span>(
	input: &mut Input<'data>,
	context: &Context,
	events: &mut Events<'data, S>,
) -> PResult<()> {
	let allowed = context.syntaxes;

	if let Some(empty) = input.attempt(|input| {
		input.spanned_with_syntax::<S, _>(|input| {
			let line_ending = input.token::<S, _>(TokenKind::LineEnding, Input::line_ending)?;
			Ok(((), line_ending))
		})
	})? {
		events.push(Event::Empty, empty.span);
		return Ok(());
	}

	if events
		.attempt(input, |input, events| {
			context.allowed_block_syntax(input, events)
		})?
		.is_some()
	{
		return Ok(());
	}

	if events
		.attempt(input, |input, events| {
			let delim = input.spanned(|input| {
				delim::opener(input, allowed, |start| context.matched_nothing(start))
					.map(Element::Delim)
			})?;
			events.piece(delim);
			context.allowed_block_syntax(input, events)
		})?
		.is_some()
	{
		return Ok(());
	}

	// a line of nothing but delimiters, like the `||` around a spoiled list
	if let Some(alone) = input.attempt(|input| {
		input.spanned_with_syntax(|input| {
			let delim = delim::delim(input, allowed)?;
			let line_ending =
				input.token::<S, _>(TokenKind::LineEnding, Input::line_ending_or_eof)?;
			let delim = Element::Delim(delim::Delim {
				alone: true,
				..delim
			});
			Ok((delim, line_ending))
		})
	})? {
		events.piece(alone);
		return Ok(());
	}

	let context = context.clone().with_scope(Scope::InlineBlock);
	let start = input.start;
	let paragraph = events.open(Container::Paragraph);
	let line = inline_block(input, &context, events)?;
	events.close(paragraph, input.span(start), line);
	Ok(())
}

/// Parse block content, writing it to `events`, and return what it spans.
///
/// A parser that gives up on what this wrote has to drop it again, as [`Events::attempt`] does.
///
/// # Errors
/// If the parse runs out of fuel. Any other failure would be a bug, since all content is block
/// content.
#[tracing::instrument(name = "block_parser", level = Level::TRACE, skip_all, fields(ok, output))]
pub fn block<'data, S: Span>(
	input: &mut Input<'data>,
	context: &Context,
	events: &mut Events<'data, S>,
) -> PResult<S> {
	// started here so that every line of the content shares it
	let context = &context.with_source_index();
	let start = input.start;
	let mut syntax = S::Syntax::default();

	// Each iteration begins at the start of a line, so the enclosing container's line prefix
	// (e.g. `> ` inside a quote) is consumed here. It matches empty when there is no container,
	// and failing it is what ends the container when a line stops being part of it. Nothing
	// begins a line where the input has ended, so no line is tried there.
	while !input.is_empty()
		&& let Some(prefix) = events.attempt(input, |input, events| {
			let prefix =
				input.token::<S, _>(TokenKind::QuotePrefix, |input| context.line_prefix(input))?;
			context.remaining_fuel().spend()?;
			line(input, context, events)?;
			Ok(prefix)
		})? {
		syntax.append(prefix);
	}

	let mut span: S = input.span(start);
	span.attach(syntax);
	Ok(span).trace()
}

// foo\n\nbar -> unstyled(text)

#[cfg(test)]
mod test {
	use std::fs::{read_dir, read_to_string};

	use pretty_assertions::assert_eq;

	use crate::{
		heading, italic, paragraph, spanned_vec,
		test_utils::{parsed, resolved_blocks, run_events},
		{context::Context, node::Blocks},
	};

	use super::block;

	#[test]
	fn simple_text() {
		let s = "foo";
		let (rem, res) = run_events(s, |input, events| {
			block::<()>(input, &Context::default(), events)
		})
		.expect("unable to parse");

		assert_eq!(rem, "");
		assert_eq!(resolved_blocks(res), spanned_vec![paragraph!("foo")]);
	}

	#[test]
	fn multi_line_text() {
		let s = "foo\nbar";
		let (rem, res) = run_events(s, |input, events| {
			block::<()>(input, &Context::default(), events)
		})
		.expect("unable to parse");

		assert_eq!(rem, "");
		assert_eq!(
			resolved_blocks(res),
			spanned_vec![paragraph!("foo"), paragraph!("bar")]
		);
	}

	#[test]
	fn heading_with_text() {
		let s = "# foo\nbar";
		let (rem, res) = run_events(s, |input, events| {
			block::<()>(input, &Context::default(), events)
		})
		.expect("unable to parse");

		assert_eq!(rem, "");
		assert_eq!(
			resolved_blocks(res),
			spanned_vec![heading!(1, "foo"), paragraph!("bar")]
		);
	}

	#[test]
	fn heading_with_blank_lines() {
		assert_eq!(
			parsed("# foo\n\n   \nbar"),
			spanned_vec![heading!(1, "foo"), paragraph!("bar")]
		);
	}

	#[test]
	/// A modifier reaches across the end of a heading into the next line.
	fn heading_with_nested_new_line() {
		assert_eq!(
			parsed("# _foo\nbar_"),
			spanned_vec![heading!(1, [italic!("foo")]), paragraph!(italic!("bar"))]
		);
	}

	#[test]
	fn large_contents() {
		let contents_files = read_dir("test_content").unwrap();
		for entry in contents_files {
			let entry = entry.unwrap();

			let content_path = entry.path().join("content.md");
			let result_path = entry.path().join("result.json");

			let markdown = read_to_string(content_path).unwrap();
			let expected = read_to_string(result_path).unwrap();

			let expected: Blocks<_> = serde_json::from_str(&expected)
				.unwrap_or_else(|err| panic!("error parsing {}: {}", entry.path().display(), err));

			assert_eq!(parsed(&markdown), expected);
		}
	}

	#[test]
	fn no_content() {
		let s = "";
		let (rem, res) = run_events(s, |input, events| {
			block::<()>(input, &Context::default(), events)
		})
		.expect("unable to parse");

		assert_eq!(rem, "");
		assert!(res.is_empty(), "{res:?}");
	}
}
