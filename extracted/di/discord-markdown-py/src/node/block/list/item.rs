use derive_where::derive_where;

use crate::{
	Input,
	context::Context,
	error::PResult,
	lossless::TokenKind,
	node::{
		Container, Events, Sequence,
		block::{inline_block, list::indent},
	},
	scope::Scope,
	span::{InputExt, Span, Syntax},
};

use super::{Type, indented};

/// Number of additional spaces required to considered an item to be nested inside the parent.
///
/// In the following example, "bar" is nested inside "foo" because it is indented by this value.
/// ```md
/// 1. foo
///   2. bar
/// ```
///
/// In the following example, "bar" is _not_ nested inside "foo" because it is indented by less
/// than this value.
/// ```md
/// 1. foo
///  2. bar
/// ```
pub const INDENT_STEP: usize = 2;

/// A list item represented by its [`Type`] and a Vec of blocks as content.
///
/// List items will only ever contain [`Block::Paragraph`] as the first item and can only contain
/// [`Block::Paragraph`] or [`Block::List`] as any additional content. However, changes to this are
/// not considered a breaking change.
///
/// [`Block::Paragraph`]: crate::node::Block::Paragraph
/// [`Block::List`]: crate::node::Block::List
#[derive_where(Debug, Clone, PartialEq, Eq; N)]
#[cfg_attr(
	feature = "serde",
	derive(serde::Serialize, serde::Deserialize),
	serde(bound(
		serialize = "N: serde::Serialize",
		deserialize = "N: serde::Deserialize<'de>"
	))
)]
pub struct Item<S: Span, N> {
	pub content: Sequence<S, N>,
}

/// Parse what a list item holds, writing it to `events`, and return what the blocks after its
/// first line span.
fn content<'data, S: Span>(
	input: &mut Input<'data>,
	context: &Context,
	item_indent: usize,
	events: &mut Events<'data, S>,
) -> PResult<S> {
	// TODO: verify that InlineBlockRule is correct here (possibly should be BlockRule)
	let block_context = context.clone().with_scope(Scope::Block);
	let start = input.start;
	let first = events.open(Container::Paragraph);
	let first_line = inline_block(input, &block_context, events)?;
	events.close(first, input.span(start), first_line);

	let rest = input.start;
	let mut syntax = S::Syntax::default();
	while let Some(prefix) = events.attempt(input, |input, events| {
		let prefix =
			input.token::<S, _>(TokenKind::QuotePrefix, |input| context.line_prefix(input))?;
		// first check if the next item is indented enough to be considered a child list
		let list = events.attempt(input, |input, events| {
			indented(input, context, item_indent, events)
		})?;
		// then we can continue parsing current list items
		if list.is_none() {
			let start = input.start;
			let paragraph = events.open(Container::Paragraph);
			let indent =
				input.token::<S, _>(TokenKind::Indent, |input| indent(input, item_indent))?;
			let mut line = inline_block::<S>(input, &block_context, events)?;
			line.attach(indent);
			events.close(paragraph, input.span(start), line);
		}
		Ok(prefix)
	})? {
		syntax.append(prefix);
	}

	let mut span: S = input.span(rest);
	span.attach(syntax);
	Ok(span)
}

/// Parse a list item with a current indent level, writing it to `events`, and return the type
/// its marker gives it. The indent level can be 0 or detected with [`super::peek_indent`].
///
/// ```
/// # use discord_markdown::{Input, node::{Events, block::list::item::item}};
/// use discord_markdown::{context::Context, node::block::list::{start_type, Type}};
///
/// let mut input = Input::from("1. foo");
/// let mut events = Events::<()>::default();
/// let kind = item(&mut input, &Context::default(), 0, start_type, &mut events)
///     .expect("should parse");
///
/// assert_eq!(input, "");
/// assert_eq!(kind, Type::Ordered(1.try_into().unwrap()));
/// // the item and the paragraph it holds, the text in that, and where each of the two closes
/// assert_eq!(events.len(), 5);
/// ```
///
/// # Errors
/// If the content does not begin with a list item at that indent level.
pub fn item<'data, S: Span>(
	input: &mut Input<'data>,
	context: &Context,
	indent_amount: usize,
	parse_type: impl FnOnce(&mut Input<'data>) -> PResult<Type>,
	events: &mut Events<'data, S>,
) -> PResult<Type> {
	let indent = input.token::<S, _>(TokenKind::Indent, |input| indent(input, indent_amount))?;
	let (kind, marker) = input.with_token::<S, _>(TokenKind::ListMarker, parse_type)?;
	let space = input.token::<S, _>(TokenKind::Whitespace, Input::space1)?;
	let item = events.open(Container::Item);
	let mut body = content::<S>(input, context, indent_amount + INDENT_STEP, events)?;
	body.attach(indent.join(marker).join(space));
	// an item has no span of its own: the list's covers it
	events.close(item, S::default(), body);
	Ok(kind)
}
