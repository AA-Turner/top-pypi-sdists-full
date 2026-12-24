use derive_where::derive_where;

use crate::{
	Input,
	context::Context,
	error::PResult,
	lossless::TokenKind,
	node::{Container, Events, Sequence, block::inline_block},
	scope::Scope,
	span::{InputExt, Span, Syntax},
};

pub const PREFIX: &str = "-#";

/// Subtext content.
#[derive_where(Debug, Clone, PartialEq, Eq; N)]
#[cfg_attr(
	feature = "serde",
	derive(serde::Serialize, serde::Deserialize),
	serde(bound(
		serialize = "N: serde::Serialize",
		deserialize = "N: serde::Deserialize<'de>"
	))
)]
pub struct Subtext<S: Span, N> {
	pub content: Sequence<S, N>,
}

/// Parse subtext content, writing it to `events`.
///
/// # Errors
/// If the data does not begin with subtext content.
pub fn subtext<'data, S: Span>(
	input: &mut Input<'data>,
	context: &Context,
	events: &mut Events<'data, S>,
) -> PResult<()> {
	let start = input.start;
	let marker = input.token::<S, _>(TokenKind::SubtextMarker, |input| input.tag(PREFIX))?;
	let space = input.token::<S, _>(TokenKind::Whitespace, Input::space1)?;
	let subtext = events.open(Container::Subtext);
	let mut text = inline_block::<S>(input, &context.clone().with_scope(Scope::Block), events)?;
	text.attach(marker.join(space));
	events.close(subtext, input.span(start), text);
	Ok(())
}

#[cfg(test)]
mod test {
	use crate::{
		context::Context,
		node::Block,
		spanned_vec,
		test_utils::{resolved_block, run_events},
		text,
	};

	use super::{Subtext, subtext};

	#[test]
	fn basic_subtext() {
		let s = "-# foo";
		let (rem, res) = run_events(s, |input, events| {
			subtext::<()>(input, &Context::default(), events)
		})
		.expect("unable to parse");

		assert_eq!(rem, "");
		assert_eq!(
			resolved_block(res),
			Block::Subtext(Subtext {
				content: spanned_vec![text!("foo")]
			})
		);
	}
}
