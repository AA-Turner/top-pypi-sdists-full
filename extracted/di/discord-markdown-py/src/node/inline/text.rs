//! Text parsing.

use std::borrow::Cow;
use std::sync::LazyLock;

use tracing::Level;

use crate::Input;
use crate::bytes::{ByteFinder, ByteSet};
use crate::context::Context;
use crate::error::{Fail, PResult};
use crate::lossless::TokenKind;
use crate::range::delim::{self, DelimChar};
use crate::scope::ScopeSet;
use crate::span::{Span, Syntax as _, Trace, token};
use crate::syntax::{Syntax, SyntaxSet};

use super::{emoji, link::detection};

/// The shrug emoticon, whose initial `¯\` would otherwise be read as an escape.
const SHRUG: &str = "_(ツ)_/¯";

/// A resolved escape sequence.
pub struct Escape<'data> {
	/// The text the sequence expands to.
	pub expansion: &'data str,
	/// How many bytes of the input the sequence covers, counting the backslash itself.
	pub consumed: usize,
}

impl Escape<'_> {
	/// Whether the backslash is dropped, rather than kept as text.
	#[must_use]
	pub fn drops_backslash(&self) -> bool {
		self.consumed > self.expansion.len()
	}
}

/// Resolve the escape sequence at the start of `rest`, which begins with a backslash.
#[must_use]
pub fn escape(rest: &str) -> Escape<'_> {
	let tail = &rest[1..];

	if tail.starts_with(SHRUG) {
		// The emoticon keeps its backslash -- `¯\_(ツ)_/¯` is text, not an escape.
		Escape {
			expansion: &rest[..=SHRUG.len()],
			consumed: 1 + SHRUG.len(),
		}
	} else if tail.starts_with("__") {
		// Allow escaping a double underscore with a single backslash.
		Escape {
			expansion: &tail[..2],
			consumed: 3,
		}
	} else {
		match tail.chars().next() {
			// TODO - Add support for non-latin languages by removing the 'ascii' bit here.
			Some(ch) if !ch.is_ascii_alphanumeric() && !ch.is_ascii_whitespace() => Escape {
				expansion: &tail[..ch.len_utf8()],
				consumed: 1 + ch.len_utf8(),
			},
			// Not an escape we recognise: the next character is alphanumeric or whitespace, or
			// the input ends here. The backslash is literal text, and nothing after it is
			// consumed, so the next character is parsed as normal text -- crucially including a
			// terminal sequence, which has to stay unconsumed for the run to end there.
			_ => Escape {
				expansion: "\\",
				consumed: 1,
			},
		}
	}
}

/// Every byte that a run of plain text has to stop at, whatever the scope or allowed syntax. A run
/// of bytes outside it is consumed without checking each character, so nothing but plain text may
/// begin inside one that [`began_in`] does not find from the byte that ends it.
///
/// That is every byte [`at_plain_char`] might reject, but for two kinds that are everywhere in
/// prose and almost never what they could be, which are found from a rarer byte after them
/// instead:
///
/// - the letter that begins a detected link, found from the `:` after its scheme or the `.` after
///   its host's first label; see [`detection::started_in`];
/// - the `#` or digit that begins a keycap emoji, found from the lead byte of the code point after
///   it; see [`emoji::unicode::insert_stop_bytes`].
///
/// Built from every syntax rather than a context's own, so that it stays a superset however the
/// context's syntax changes. A byte that continues a character is never in it, and the lead byte
/// of every character that could begin an emoji is, so a run ends on a character boundary.
static STOPS: LazyLock<ByteFinder> = LazyLock::new(|| {
	let mut stops = ByteSet::default();
	stops.insert(b'\\');
	for scope in ScopeSet::all() {
		scope.insert_boundary_bytes(&mut stops);
	}
	emoji::unicode::insert_stop_bytes(&mut stops);
	for syntax in SyntaxSet::all() - Syntax::DetectedLink {
		syntax.insert_first_bytes(&mut stops);
	}
	stops.extend((0..0x80).filter(|&byte| DelimChar::from_char(char::from(byte)).is_some()));
	detection::insert_anchor_bytes(&mut stops);
	// A link is only found from the byte after its scheme or first label if a run reaches that
	// byte, so one written with a byte that stops a run has to stop it where it begins.
	if !detection::leads_avoid(&stops) {
		Syntax::DetectedLink.insert_first_bytes(&mut stops);
	}
	ByteFinder::new(stops)
});

/// Whether the next character is plain text: not a backslash, and not the start of anything else
/// the inline parser reads.
fn at_plain_char(input: &Input, context: &Context) -> bool {
	input.as_bytes().first().is_some_and(|&byte| byte != b'\\')
		&& !context.at_terminal(input)
		&& !emoji::unicode::begins(input)
		&& !context.starts_syntax(input)
		// a modifier delimiter, which the inline parser records instead
		&& !delim::starts_delimiter(input, context.syntaxes)
}

/// The offset at which something other than plain text began within the first `end` bytes of
/// `input`, a run of bytes outside [`STOPS`], if the byte after the run shows that something did.
///
/// These are what [`STOPS`] leaves out, so [`at_plain_char`] rejects the character at the offset.
fn began_in(input: &Input, end: usize, context: &Context) -> Option<usize> {
	let bytes = input.as_bytes();
	let last = end - 1;
	// Only the first code point of an emoji is ASCII, so one that begins with the last byte of
	// the run carries on outside ASCII.
	if bytes.get(end).is_some_and(|byte| !byte.is_ascii())
		&& bytes[last].is_ascii()
		&& emoji::unicode::may_start_with(bytes[last])
		&& emoji::unicode::begins(&input[last..])
	{
		return Some(last);
	}

	if context.syntaxes.contains(Syntax::DetectedLink) {
		detection::started_in(input, end)
	} else {
		None
	}
}

/// Parse text.
///
/// This is the fallback rule which successfully parses any non-empty content up to the
/// context's terminal sequence, an emoji, or the start of any of [`Context::syntaxes`]. It returns
/// the unescaped text, with the runs of it and the backslashes the escapes dropped. The text is
/// borrowed from the input unless an escape dropped a backslash.
///
/// # Errors
/// If no text begins the input.
// \\([^0-9A-Za-z\s])
#[tracing::instrument(name = "text_parser", level = Level::TRACE, skip_all, fields(ok, output))]
pub fn text<'data, S: Span>(
	input: &mut Input<'data>,
	context: &Context,
) -> PResult<(Cow<'data, str>, S::Syntax)> {
	let start = input.start;
	let source = input.content;
	// the text before the last dropped backslash, once there is one
	let mut unescaped = String::new();
	let mut syntax = S::Syntax::default();
	// where the run of text since the last dropped backslash begins
	let mut run = start;

	let stops = &*STOPS;

	loop {
		let plain = stops.find_in(input.as_bytes());
		if plain > 0 {
			if let Some(began) = began_in(input, plain, context) {
				input.advance(began);
				break;
			}
			input.advance(plain);
		}
		// Only an emoji begins outside ASCII, so whatever else is there is plain text, and a
		// script that shares its lead byte with an emoji would otherwise stop at every character.
		let other_script = emoji::unicode::other_script_len(input);
		if other_script > 0 {
			input.advance(other_script);
			continue;
		}
		if at_plain_char(input, context) {
			input.any_char()?;
			continue;
		}
		// anything else that is not plain text ends the run
		if !input.starts_with('\\') {
			break;
		}
		// An escape that keeps its backslash expands to exactly what it covers, and one that drops
		// it expands to what follows it, so the text is the runs between dropped backslashes.
		let escape = escape(input);
		debug_assert_eq!(
			escape.expansion,
			&input[usize::from(escape.drops_backslash())..escape.consumed]
		);
		if escape.drops_backslash() {
			let backslash = input.start;
			unescaped.push_str(&source[run - start..backslash - start]);
			syntax.append(token::<S>(TokenKind::Text, run, backslash));
			syntax.append(token::<S>(TokenKind::Escape, backslash, backslash + 1));
			run = backslash + 1;
		}
		input.advance(escape.consumed);
	}

	if input.start == start {
		return Err(Fail::NoMatch);
	}
	let last = &source[run - start..input.start - start];
	let text = if run == start {
		Cow::Borrowed(last)
	} else {
		unescaped.push_str(last);
		Cow::Owned(unescaped)
	};
	syntax.append(token::<S>(TokenKind::Text, run, input.start));
	Ok((text, syntax)).trace()
}

#[cfg(test)]
mod test {
	use std::borrow::Cow;

	use super::{STOPS, at_plain_char, escape, text};
	use crate::{
		Input,
		context::{Context, Options},
		error::Fail,
		node::inline::{emoji, link::detection},
		scope::{Scope, ScopeSet},
		syntax::{Syntax, SyntaxSet},
		test_utils::run,
	};

	/// Where text ends when [`at_plain_char`] is asked of every character, which is what skipping
	/// a run of them has to come to.
	fn plain_len(s: &str, context: &Context) -> usize {
		let mut input = Input::from(s);
		loop {
			if at_plain_char(&input, context) {
				input.any_char().expect("a plain character");
			} else if input.starts_with('\\') {
				let consumed = escape(&input).consumed;
				input.advance(consumed);
			} else {
				return input.start;
			}
		}
	}

	/// Text ends where it would if it checked every character, wherever a link or a keycap begins
	/// inside a run that is skipped whole: at the start of the run or further in, after a word
	/// or a space, after an escape, and where what looks like one is not.
	#[test]
	fn runs_end_where_reading_each_character_does() {
		const PIECES: [&str; 34] = [
			"a",
			"h",
			"d",
			" ",
			"1",
			"#",
			"*",
			"_",
			".",
			":",
			"/",
			"://",
			"\\",
			"\n",
			"<",
			"http",
			"https",
			"dev",
			"www",
			"ptb",
			"canary",
			"discord",
			"discordapp",
			"gg/a",
			"com/invite/a",
			"\u{fe0f}\u{20e3}",
			"\u{20e3}",
			"é",
			"\u{1f44d}",
			"©",
			"か",
			"…",
			"！",
			"\u{fe0f}",
		];

		let contexts = [
			Context::default(),
			Context::new(Options {
				syntaxes: SyntaxSet::all() - Syntax::DetectedLink,
				..Default::default()
			}),
			Context::default().with_scope(Scope::MaskedLinkText),
		];

		let mut s = String::new();
		for first in PIECES {
			for second in PIECES {
				for third in PIECES {
					for fourth in ["", "x", "."] {
						s.clear();
						s.extend([first, second, third, fourth]);
						for context in &contexts {
							let expected = plain_len(&s, context);
							let consumed = match run(&s, |input| text::<()>(input, context)) {
								Ok((rest, _)) => s.len() - rest.len(),
								Err(Fail::NoMatch) => 0,
								Err(Fail::OutOfFuel) => panic!("{s:?} ran out of fuel"),
							};
							assert_eq!(consumed, expected, "{s:?} with {:?}", context.syntaxes);
						}
					}
				}
			}
		}
	}

	/// The letters that begin a detected link, `#` and the digits are everywhere in prose, so a
	/// run of text reads through them rather than stopping at each.
	#[test]
	fn runs_read_through_letters_and_digits() {
		assert!(detection::leads_avoid(STOPS.set()));
		for byte in *b"abcdefghijklmnopqrstuvwxyz0123456789# ,'!?-" {
			assert!(!STOPS.set().contains(byte), "{:?}", char::from(byte));
		}
	}

	/// A run of text ends on a character boundary: no byte that continues a character stops one.
	#[test]
	fn runs_end_on_character_boundaries() {
		for byte in 0x80..0xC0 {
			assert!(!STOPS.set().contains(byte), "{byte:#x}");
		}
	}

	/// Nothing but an emoji begins outside ASCII: no scope ends there and no syntax starts
	/// there, so a character that begins no emoji is plain text wherever it is.
	#[test]
	fn only_an_emoji_begins_outside_ascii() {
		for byte in 0x80..=0xFF {
			assert!(!Scope::is_boundary_byte(byte), "{byte:#x}");
			assert!(Syntax::starting_with(byte).is_empty(), "{byte:#x}");
		}

		let contexts = [
			Context::default(),
			Context::default().with_scope(Scope::MaskedLinkText),
		];
		for ch in [
			'é', 'д', 'か', '日', '한', '…', '！', '\u{a0}', '\u{fe0f}', '\u{20e3}',
		] {
			let s = format!("{ch}x");
			assert_eq!(
				emoji::unicode::other_script_len(&s),
				ch.len_utf8(),
				"{ch:?}"
			);
			for context in &contexts {
				assert!(at_plain_char(&Input::from(&*s), context), "{ch:?}");
			}
		}
		// what an emoji could begin with is left for a closer look, emoji or not
		for s in ["\u{1f44d}", "©", "\u{2122}x", "x"] {
			assert_eq!(emoji::unicode::other_script_len(s), 0, "{s:?}");
		}
	}

	/// A byte outside [`STOPS`] is skipped without [`at_plain_char`], so it has to be plain text
	/// in every scope, nested in every other, whatever follows it: a run of itself, as a delimiter
	/// would be, or any other byte. Too little follows it here to make a link or a keycap of it,
	/// which are what [`super::began_in`] finds instead.
	#[test]
	fn stops_cover_everything_but_plain_text() {
		let contexts = ScopeSet::all()
			.iter()
			.map(|scope| {
				ScopeSet::all()
					.iter()
					.fold(Context::default(), Context::with_scope)
					.with_scope(scope)
			})
			.collect::<Vec<_>>();

		for byte in (0..0x80).filter(|&byte| !STOPS.set().contains(byte)) {
			let ch = char::from(byte);
			let inputs = (0..0x80)
				.map(|next| format!("{ch}{}x", char::from(next)))
				.chain([ch.to_string().repeat(4)]);
			for s in inputs {
				for context in &contexts {
					assert!(
						at_plain_char(&Input::from(&*s), context),
						"{s:?} is not plain text in {:?}",
						context.scope
					);
				}
			}
		}
	}

	#[test]
	fn simple_text() {
		let s = r"foo bar";
		let (rem, (res, ())) =
			run(s, |input| text::<()>(input, &Context::default())).expect("unable to parse");
		assert_eq!(rem, "");
		assert_eq!(res, "foo bar");
	}

	#[test]
	fn escaped_text() {
		let s = r"foo\_1bar";
		let (rem, (res, ())) =
			run(s, |input| text::<()>(input, &Context::default())).expect("unable to parse");
		assert_eq!(rem, "");
		assert_eq!(res, "foo_1bar");
	}

	#[test]
	fn escaped_backslash() {
		let s = r"foo\\1bar";
		let (rem, (res, ())) =
			run(s, |input| text::<()>(input, &Context::default())).expect("unable to parse");
		assert_eq!(rem, "");
		assert_eq!(res, r"foo\1bar");
	}

	#[test]
	fn shrug() {
		let s = r"¯\_(ツ)_/¯";
		let (rem, (res, ())) =
			run(s, |input| text::<()>(input, &Context::default())).expect("unable to parse");
		assert_eq!(rem, "");
		assert_eq!(res, r"¯\_(ツ)_/¯");
	}

	/// A backslash before a character that cannot be escaped is literal text, and does not stop
	/// the run.
	#[test]
	fn unrecognised_escape_is_literal() {
		for (s, expected) in [
			(r"foo\bar", r"foo\bar"),
			(r"foo\ bar", r"foo\ bar"),
			(r"foo\9bar", r"foo\9bar"),
		] {
			let (rem, (res, ())) =
				run(s, |input| text::<()>(input, &Context::default())).expect("unable to parse");
			assert_eq!(rem, "", "unexpected input remaining for {s:?}");
			assert_eq!(res, expected, "unexpected output for {s:?}");
		}
	}

	/// A backslash at the very end of the input is literal text. nom's `escaped_transform`
	/// rejected this outright, which is one of the reasons the escape loop was spelled out by hand.
	#[test]
	fn trailing_backslash_is_literal() {
		let s = r"foo\";
		let (rem, (res, ())) =
			run(s, |input| text::<()>(input, &Context::default())).expect("unable to parse");
		assert_eq!(rem, "");
		assert_eq!(res, r"foo\");
	}

	/// An unrecognised escape must not retroactively disable the escapes before it, which is what
	/// happened while a failed run was being retried one character at a time.
	#[test]
	fn unrecognised_escape_does_not_disable_earlier_escapes() {
		for (s, expected) in [(r"a\_b\_c \z", r"a_b_c \z"), ("a\\_b\\_c \\", "a_b_c \\")] {
			let (rem, (res, ())) =
				run(s, |input| text::<()>(input, &Context::default())).expect("unable to parse");
			assert_eq!(rem, "", "unexpected input remaining for {s:?}");
			assert_eq!(res, expected, "unexpected output for {s:?}");
		}
	}

	/// A terminal sequence after an unrecognised escape has to stay unconsumed, or the run would
	/// swallow the character that ends it.
	#[test]
	fn unrecognised_escape_does_not_consume_terminal_sequence() {
		let s = "foo\\\nbar";
		// a paragraph's line, which ends at the newline
		let context = Context::default().with_scope(Scope::InlineBlock);
		let (rem, (res, ())) =
			run(s, |input| text::<()>(input, &context)).expect("unable to parse");
		assert_eq!(rem, "\nbar");
		assert_eq!(res, "foo\\");
	}

	/// Text borrows from the input unless an escape dropped a backslash, which only an owned copy
	/// can leave out.
	#[test]
	fn borrows_unless_a_backslash_is_dropped() {
		for (s, borrowed) in [
			("foo bar", true),
			(r"¯\_(ツ)_/¯", true),
			(r"foo\bar", true),
			(r"foo\", true),
			(r"foo\_bar", false),
			(r"\*foo", false),
			(r"foo\\", false),
		] {
			let (_, (res, ())) =
				run(s, |input| text::<()>(input, &Context::default())).expect("unable to parse");
			assert_eq!(
				matches!(res, Cow::Borrowed(_)),
				borrowed,
				"unexpected ownership for {s:?}"
			);
		}
	}
}
