use crate::{
	Input,
	context::Context,
	error::{Fail, PResult},
	href::Href,
	lossless::TokenKind,
	node::inline::link::{link_chars, parse_and_validate_url, schemaless_domain, scheme},
	span::{InputExt, Span, Syntax, Trace},
};

use super::{LINK_TERMINAL, Scope, auto};

/// How many bytes of a bare destination one unit of fuel validates.
///
/// Validation reads the whole destination, and destinations nest: in `[a](x:[b](y:…))` the inner
/// one is part of the outer one, so when the outer one closes and then fails validation, the same
/// bytes are validated again for the inner one. A flat unit per destination would let a run of
/// those cost quadratically more for the same fuel.
///
/// The price is a balance. The worst 4000-character message validates about 2.6 MB this way in
/// each parse round -- some 325 nested destinations that one title closes, over a tail of 4-byte
/// characters -- and can send the parse through all four rounds, so a fine price fails a message
/// for lack of fuel: at 64 bytes a unit that message needs over 160k. At this size it needs about
/// a quarter of [`crate::DEFAULT_FUEL`], well inside the half that
/// `default_fuel_covers_worst_case_message_content` holds it to, and the default budget still
/// stops validation after about 50 MB, on the order of 200ms. Nearly every real URL is shorter
/// than one unit's worth and pays nothing.
///
/// [`crate::Options::fuel`] quotes this figure.
const VALIDATED_BYTES_PER_FUEL: usize = 1024;

/// The characters that can open a title. Whichever one opens it also closes it.
const TITLE_QUOTES: [char; 2] = ['"', '\''];
/// The character that makes the next of [`TITLE_QUOTES`] or [`TITLE_ESCAPE`] stand for itself.
const TITLE_ESCAPE: char = '\\';

/// Whether a backslash before `ch` escapes it.
fn is_escapable(ch: char) -> bool {
	ch == TITLE_ESCAPE || TITLE_QUOTES.contains(&ch)
}

/// Parse a masked link title, quoted with either `"` or `'`.
///
/// A backslash escapes either quote or another backslash; before anything else it is literal.
fn parse_title(input: &mut Input) -> PResult<String> {
	let quote = input.satisfy(|ch| TITLE_QUOTES.contains(&ch))?;
	let mut title = String::new();
	loop {
		title.push_str(input.take_while(|ch| ch != quote && ch != TITLE_ESCAPE));
		if input.char(quote).is_ok() {
			break;
		}
		input.char(TITLE_ESCAPE)?;
		match input.satisfy(is_escapable) {
			Ok(escaped) => title.push(escaped),
			Err(_) => title.push(TITLE_ESCAPE),
		}
	}
	if title.is_empty() {
		Err(Fail::NoMatch)
	} else {
		Ok(title)
	}
}

/// Whether a masked link closes at `input`, where its destination's run of link characters ended:
/// with a `)`, or with a title and then one.
///
/// Every `](` in a destination opens one of its own, and each one left unclosed reads on to where
/// the outer one ends, so in a run of openers they all end here. The answer is the same for each,
/// and it is kept so that a long title -- or a quote that never closes -- is read once rather
/// than once for every opener before it.
fn closes(input: &Input, context: &Context) -> PResult<bool> {
	// Only a title takes any reading, and one comes after a space or a tab.
	match input.as_bytes().first() {
		Some(&LINK_TERMINAL) => return Ok(true),
		Some(b' ' | b'\t') => {}
		_ => return Ok(false),
	}

	let known = context
		.masked_destinations
		.as_ref()
		.and_then(|destinations| destinations.borrow().closes.get(&input.start).copied());
	if let Some(closes) = known {
		return Ok(closes);
	}

	let mut ahead = *input;
	ahead.attempt(|input| {
		input.space1()?;
		parse_title(input)
	})?;
	let closes = ahead.as_bytes().first() == Some(&LINK_TERMINAL);

	if let Some(destinations) = &context.masked_destinations {
		destinations.borrow_mut().closes.insert(input.start, closes);
	}
	Ok(closes)
}

/// Parse the link segment of a masked link, including its title. Also returns whether the URL was
/// wrapped in `<>`.
///
/// The title is shown to the reader on hover, so it carries the same guard as the text segment: a
/// title that reads as a link masks a destination the reader never sees. Like the text segment's,
/// that guard is the caller's to run.
///
/// A bare destination is only validated once the link is known to close after it. In a run of
/// openers that never close, each destination is most of the input, and validating first would
/// read all of it at every opener for links that cannot be links anyway. This way those cost
/// their share of a scan, which [`link_chars`] reads once between them, and no validation.
///
/// # Errors
/// If the content does not begin with a link segment.
#[tracing::instrument(name = "segment_parser", level = "trace", skip_all, fields(ok, output))]
pub fn segment<S: Span>(
	input: &mut Input,
	context: &Context,
) -> PResult<(Href, bool, Option<String>, S::Syntax)> {
	let link_grammar = context.clone().with_scope(Scope::MaskedLinkLink);

	let open = input.token::<S, _>(TokenKind::DestinationOpen, |input| input.char('('))?;
	// TODO: handle matched parentheses inside the link content
	let auto = input.attempt(|input| auto::auto::<S>(input, context))?;
	let bracketed = auto.is_some();
	let (url, url_syntax) = if let Some(auto) = auto {
		auto
	} else {
		// Check the bounded set of possible prefixes before scanning the destination.
		if !scheme::ALL.iter().any(|scheme| {
			let len = scheme.name().len();
			input.as_bytes().get(len) == Some(&b':')
				&& input.as_bytes()[..len].eq_ignore_ascii_case(scheme.name().as_bytes())
				&& scheme.allowed_by(context.dev_links)
		}) && schemaless_domain(input).is_none()
		{
			// Charge the same fuel as a failed URL scan.
			context.remaining_fuel().spend()?;
			return Err(Fail::NoMatch);
		}

		let (text, syntax) =
			input.with_token::<S, _>(TokenKind::Url, |input| link_chars(input, &link_grammar))?;
		if !closes(input, context)? {
			return Err(Fail::NoMatch);
		}
		// Charged before the work, and whether or not the URL turns out to be valid.
		for _ in 0..text.len() / VALIDATED_BYTES_PER_FUEL {
			context.remaining_fuel().spend()?;
		}
		let url = parse_and_validate_url(text, context.dev_links).ok_or(Fail::NoMatch)?;
		(url, syntax)
	};
	let title = input.attempt(|input| {
		let space = input.token::<S, _>(TokenKind::Whitespace, Input::space1)?;
		let (title, title_syntax) = input.with_token::<S, _>(TokenKind::Title, parse_title)?;
		Ok((title, space.join(title_syntax)))
	})?;
	let close = input.token::<S, _>(TokenKind::DestinationClose, |input| input.char(')'))?;

	let (title, title_syntax) = match title {
		Some((title, syntax)) => (Some(title), syntax),
		None => (None, S::Syntax::default()),
	};
	let syntax = open.join(url_syntax).join(title_syntax).join(close);
	Ok((url, bracketed, title, syntax)).trace()
}
