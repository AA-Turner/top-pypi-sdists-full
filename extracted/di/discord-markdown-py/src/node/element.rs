use std::borrow::Cow;

use derive_where::derive_where;

use crate::{
	range::delim::Delim,
	span::{Span, Spanned},
};

use super::{
	Sequence,
	inline::{
		code_block::CodeBlock, emoji::Emoji, link::Link, mention::Mention, timestamp::Timestamp,
	},
};

/// A piece of inline content mid-parse. Modifiers are still the [`Delim`] runs that
/// [`crate::range::resolve`] pairs into the modifiers of the finished tree, turning the rest into
/// [`super::Inline`]s.
///
/// Blocks are not among them: the parse writes those as [`super::Event`]s around their pieces.
#[derive_where(Debug, Clone, PartialEq, Eq)]
pub enum Element<'data, S: Span> {
	Delim(Delim),
	Emoji(Emoji<'data>),
	Timestamp(Timestamp),
	Mention(Mention),
	/// Boxed, as a link is several times the size of anything else here.
	Link(Box<Link<S, Element<'data, S>>>),
	Code(Cow<'data, str>),
	CodeBlock(CodeBlock<'data>),
	Text(Cow<'data, str>),
}

/// An [`Element`] wrapped in a span.
pub type SpannedElement<'data, S> = Spanned<Element<'data, S>, S>;
/// A vec of [`Element`]s, all of which are wrapped in a span.
pub type Elements<'data, S> = Sequence<S, Element<'data, S>>;

impl<S: Span> Element<'_, S> {
	/// Text content of this element. Returns [`None`] if it has no text content. Link text is not
	/// among it, being a scope of its own.
	#[must_use]
	pub fn text(&self) -> Option<String> {
		Some(match self {
			Self::Code(code) => code.clone().into_owned(),
			Self::CodeBlock(CodeBlock { content, .. }) => content.clone(),
			Self::Emoji(Emoji::Unicode(code_point)) => code_point.to_string(),
			Self::Link(link) if link.text.is_none() => link.url.to_string(),
			Self::Mention(mention) => mention.to_string(),
			Self::Text(text) => text.clone().into_owned(),
			Self::Delim(_) | Self::Timestamp(_) | Self::Emoji(Emoji::Custom(_)) | Self::Link(_) => {
				return None;
			}
		})
	}

	/// Text content of this element, as [`super::Inline::content`] reads it once resolved, less
	/// the delimiters.
	#[must_use]
	pub fn content(&self) -> String {
		self.text().unwrap_or_default()
	}
}
