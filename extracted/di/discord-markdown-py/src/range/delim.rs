//! Delimiter runs, recorded while parsing and paired by [`super::resolve`].

use std::{borrow::Cow, fmt::Debug};

use variant_struct::VariantStruct;

use crate::{
	Input,
	error::{Fail, PResult},
	node::modifier::ModifierKind,
	syntax::{Syntax, SyntaxSet},
};

/// A byte offset in the input.
#[derive(Debug, Default, Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct Offset(usize);

/// A character whose runs delimit modifiers.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, VariantStruct)]
pub enum DelimChar {
	Asterisk,
	Underscore,
	Tilde,
	Pipe,
}

impl DelimChar {
	#[must_use]
	pub const fn from_char(ch: char) -> Option<Self> {
		Some(match ch {
			'*' => Self::Asterisk,
			'_' => Self::Underscore,
			'~' => Self::Tilde,
			'|' => Self::Pipe,
			_ => return None,
		})
	}

	#[must_use]
	pub const fn char(self) -> char {
		match self {
			Self::Asterisk => '*',
			Self::Underscore => '_',
			Self::Tilde => '~',
			Self::Pipe => '|',
		}
	}

	/// A run of `len` of it, as text. Borrowed unless it is longer than any run written by hand.
	#[must_use]
	pub fn run(self, len: usize) -> Cow<'static, str> {
		let run = match self {
			Self::Asterisk => "********************************",
			Self::Underscore => "________________________________",
			Self::Tilde => "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
			Self::Pipe => "||||||||||||||||||||||||||||||||",
		};
		match run.get(..len) {
			Some(run) => Cow::Borrowed(run),
			None => Cow::Owned(self.char().to_string().repeat(len)),
		}
	}

	/// The kinds its runs can delimit.
	#[must_use]
	pub const fn kinds(self) -> &'static [ModifierKind] {
		match self {
			Self::Asterisk => &[ModifierKind::Bold, ModifierKind::Italic],
			Self::Underscore => &[ModifierKind::Underline, ModifierKind::Italic],
			Self::Tilde => &[ModifierKind::Strikethrough],
			Self::Pipe => &[ModifierKind::Spoiler],
		}
	}

	/// The shortest run that is a delimiter under `allowed`: a lone `~` or `|` is text, and so is a
	/// lone `*` or `_` whose italic is not allowed.
	#[must_use]
	pub fn min_len(self, allowed: SyntaxSet) -> usize {
		// an italic is the one kind written with a single character
		if self.writes_italic(allowed) {
			ModifierKind::Italic.delimiter_len()
		} else {
			ModifierKind::Bold.delimiter_len()
		}
	}

	/// The syntaxes its runs write.
	#[must_use]
	pub const fn syntaxes(self) -> SyntaxSet {
		match self {
			Self::Asterisk => enumset::enum_set!(Syntax::Bold | Syntax::AsteriskItalic),
			Self::Underscore => enumset::enum_set!(Syntax::Underline | Syntax::UnderscoreItalic),
			Self::Tilde => enumset::enum_set!(Syntax::Strikethrough),
			Self::Pipe => enumset::enum_set!(Syntax::Spoiler),
		}
	}

	/// The syntax a run of it writes an italic with, if any.
	#[must_use]
	pub const fn italic(self) -> Option<Syntax> {
		match self {
			Self::Asterisk => Some(Syntax::AsteriskItalic),
			Self::Underscore => Some(Syntax::UnderscoreItalic),
			Self::Tilde | Self::Pipe => None,
		}
	}

	/// Whether its runs can write an italic under `allowed`.
	#[must_use]
	pub fn writes_italic(self, allowed: SyntaxSet) -> bool {
		self.italic().is_some_and(|italic| allowed.contains(italic))
	}

	/// Whether any of its syntaxes is allowed.
	#[must_use]
	pub fn allowed(self, allowed: SyntaxSet) -> bool {
		!self.syntaxes().is_disjoint(allowed)
	}

	/// What a run of `len` between `prev` and `next` can do.
	#[must_use]
	pub fn flanking(
		self,
		len: usize,
		prev: Neighbor,
		next: Neighbor,
		spoiler: SpoilerState,
	) -> Flanking {
		match self {
			// `1 * 2 * 3` is not italic, but `** foo**` and `**foo **` are bold
			Self::Asterisk => Flanking {
				opens: len >= 2 || !next.is_whitespace(),
				closes: true,
			},
			// `snake_case` holds no delimiter, and `Endemic_(` cannot open one
			Self::Underscore => {
				let after_word = prev.is_word();
				let intraword = after_word && next.is_word();
				Flanking {
					opens: !(intraword || after_word && next == Neighbor::Char('(')),
					closes: !intraword,
				}
			}
			// a spoiler cannot hold a spoiler, so inside one `||` can only close it
			Self::Pipe => Flanking {
				opens: spoiler == SpoilerState::Closed,
				closes: true,
			},
			Self::Tilde => Flanking {
				opens: true,
				closes: true,
			},
		}
	}

	/// Whether a run of `remaining` that could open does so, rather than closing an opener with
	/// `opener` left. `later` is the longest run after it that could close.
	///
	/// Only an italic yields like this, so without one allowed a run always closes: with
	/// [`Syntax::AsteriskItalic`] off, `**a *b* c**` is a bold.
	#[must_use]
	pub fn opens_instead(
		self,
		remaining: usize,
		opener: usize,
		later: usize,
		allowed: SyntaxSet,
	) -> bool {
		if !self.writes_italic(allowed) {
			return false;
		}
		// a lone `*` does not close a `**`, so `**a *b* c**` holds an italic -- though it closes
		// the italic half of a `***` -- or, with nothing later to close it, `__a_`
		let shorter = remaining < opener
			&& !remaining.is_multiple_of(2)
			&& opener.is_multiple_of(2)
			&& later >= remaining;
		// and a `**` that something later can close opens a bold, so `*a **b** c*` holds one: an
		// italic yields to a bold
		let longer = remaining > opener && later >= remaining;
		shorter || longer
	}

	/// The kind of range a pair of runs spends on. [`None`] if they cannot pair.
	#[must_use]
	pub fn spend(
		self,
		remaining: usize,
		opener: usize,
		allowed: SyntaxSet,
	) -> Option<ModifierKind> {
		let both = remaining.min(opener);
		// `***foo***` is a bold around an italic, so an odd pair of runs spends one first -- unless
		// there is no italic to spend, when it is a bold with a `*` of text either side
		let odd = !remaining.is_multiple_of(2)
			&& !opener.is_multiple_of(2)
			&& self.writes_italic(allowed);
		Some(match self {
			Self::Asterisk if both >= 2 && !odd && allowed.contains(Syntax::Bold) => {
				ModifierKind::Bold
			}
			Self::Underscore if both >= 2 && allowed.contains(Syntax::Underline) => {
				ModifierKind::Underline
			}
			Self::Asterisk | Self::Underscore if self.writes_italic(allowed) => {
				ModifierKind::Italic
			}
			Self::Tilde if both >= 2 => ModifierKind::Strikethrough,
			Self::Pipe if both >= 2 => ModifierKind::Spoiler,
			_ => return None,
		})
	}
}

/// Whether a spoiler is open where a delimiter run sits.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum SpoilerState {
	Open,
	Closed,
}

/// Whether a delimiter run can open a range and whether it can close one.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Flanking {
	pub opens: bool,
	pub closes: bool,
}

/// What sits beside a delimiter run.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Neighbor {
	Char(char),
	/// An atom, like a mention: neither a word character nor whitespace.
	Atom,
}

impl Neighbor {
	pub const LINE_END: Self = Self::Char('\n');

	#[must_use]
	pub fn is_whitespace(self) -> bool {
		matches!(self, Self::Char(ch) if ch.is_whitespace())
	}

	#[must_use]
	pub fn is_word(self) -> bool {
		matches!(self, Self::Char(ch) if ch.is_alphanumeric())
	}
}

/// A run of one modifier delimiter character, recorded while parsing and consumed by
/// [`super::resolve`].
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Delim {
	pub ch: DelimChar,
	pub len: usize,
	pub start: Offset,
	/// Whether block syntax was recognized after it on the same line, as in `*1. foo`.
	pub before_block: bool,
	/// Whether it is alone on its line, like the `||` around a spoiled list.
	pub alone: bool,
}

/// The allowed delimiter character `text` begins with, and the byte it is written as: every one
/// of them is ASCII.
fn first(text: &str, allowed: SyntaxSet) -> Option<(DelimChar, u8)> {
	let &byte = text.as_bytes().first()?;
	DelimChar::from_char(char::from(byte))
		.filter(|ch| ch.allowed(allowed))
		.map(|ch| (ch, byte))
}

/// Whether a delimiter run that [`delim`] would read begins `text`. Text stops here.
#[must_use]
pub fn starts_delimiter(text: &str, allowed: SyntaxSet) -> bool {
	first(text, allowed).is_some_and(|(ch, byte)| {
		let min_len = ch.min_len(allowed);
		text.as_bytes()
			.get(..min_len)
			.is_some_and(|run| run.iter().all(|&next| next == byte))
	})
}

/// Parse a run of one delimiter character.
///
/// # Errors
/// If the input does not begin with an allowed delimiter.
pub fn delim(input: &mut Input, allowed: SyntaxSet) -> PResult<Delim> {
	let (ch, byte) = first(input, allowed).ok_or(Fail::NoMatch)?;
	let len = input
		.as_bytes()
		.iter()
		.take_while(|&&next| next == byte)
		.count();
	if len < ch.min_len(allowed) {
		return Err(Fail::NoMatch);
	}
	let start = Offset(input.start);
	input.advance(len);
	Ok(Delim {
		ch,
		len,
		start,
		before_block: false,
		alone: false,
	})
}

/// Parse a run of delimiters opening block syntax on the same line, as `*` does in `*1. foo`. It
/// must be followed by a non-space, so `* foo` stays a list bullet, and must not start at an
/// offset `disabled` rules out: an opener that went unmatched last time, whose line is a paragraph.
///
/// An opener whose delimiter never appears again cannot be matched, so it is refused outright
/// rather than costing [`super::resolve`] a round to find that out.
///
/// # Errors
/// If the input does not begin with such a run.
pub fn opener(
	input: &mut Input,
	allowed: SyntaxSet,
	disabled: impl Fn(Offset) -> bool,
) -> PResult<Delim> {
	let delim = delim(input, allowed)?;
	if input.peek().is_none_or(char::is_whitespace) {
		return Err(Fail::NoMatch);
	}
	let closer = delim
		.ch
		.char()
		.to_string()
		.repeat(delim.ch.min_len(allowed));
	if disabled(delim.start) || !input.contains(&closer) {
		return Err(Fail::NoMatch);
	}
	Ok(Delim {
		before_block: true,
		..delim
	})
}

#[cfg(test)]
mod test {
	use std::borrow::Cow;

	use super::DelimChar;
	use crate::{
		node::modifier::ModifierKind,
		syntax::{Syntax, SyntaxSet},
	};

	/// The shortest delimiter is the shortest of the kinds a character can write, less an italic
	/// that is not allowed, whichever syntaxes are.
	#[test]
	fn shortest_run_is_the_shortest_kind() {
		let italics = [
			SyntaxSet::empty(),
			Syntax::AsteriskItalic.into(),
			Syntax::UnderscoreItalic.into(),
			Syntax::ITALIC,
		];
		for ch in [
			DelimChar::Asterisk,
			DelimChar::Underscore,
			DelimChar::Tilde,
			DelimChar::Pipe,
		] {
			for italic in italics {
				for allowed in [italic, (SyntaxSet::all() - Syntax::ITALIC) | italic] {
					let shortest = ch
						.kinds()
						.iter()
						.filter(|&&kind| kind != ModifierKind::Italic || ch.writes_italic(allowed))
						.map(|kind| kind.delimiter_len())
						.min();
					assert_eq!(
						Some(ch.min_len(allowed)),
						shortest,
						"{ch:?} with {allowed:?}"
					);
				}
			}
		}
	}

	/// A run is its character repeated, however long, and borrowed while it is short.
	#[test]
	fn runs_repeat_their_character() {
		for ch in [
			DelimChar::Asterisk,
			DelimChar::Underscore,
			DelimChar::Tilde,
			DelimChar::Pipe,
		] {
			for len in 0..=40 {
				let run = ch.run(len);
				assert_eq!(run, ch.char().to_string().repeat(len));
				assert_eq!(matches!(run, Cow::Borrowed(_)), len <= 32, "{len}");
			}
		}
	}
}
