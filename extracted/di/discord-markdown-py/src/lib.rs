#![warn(clippy::pedantic)]
#![cfg_attr(test, allow(clippy::similar_names))]
#![doc = include_str!("../README.md")]

use std::fmt::Debug;

use context::Context;
pub use context::{DEFAULT_FUEL, Options};
use error::{Error, Fail};

use node::{Blocks, Events};
use range::Unmatched;
use rustc_hash::FxHashSet;
use span::Spanned;

/// Context for parsing markdown content.
pub mod context;
/// Error types for the parser.
pub mod error;
pub mod lossless;
/// Markdown nodes.
pub mod node;
pub mod range;
/// Scopes a parser enters, which shape the parsers inside them.
pub mod scope;
/// Spans for Markdown nodes
pub mod span;
/// The syntax a caller can enable or disable.
pub mod syntax;
#[cfg(test)]
mod test_utils;

#[doc(hidden)]
pub mod macros;

/// Sets of bytes and scans for them.
#[doc(inline)]
pub use discord_markdown_bytes as bytes;
/// The URL a link carries.
#[doc(inline)]
pub use discord_markdown_href as href;
#[doc(inline)]
pub use discord_markdown_input::Input;
use span::Span;
use tracing::Level;

/// Parse markdown content.
///
/// # Errors
/// If parsing fails. Ideally this should never happen, since all content is markdown content.
#[tracing::instrument(ret, err, level = Level::DEBUG)]
pub fn parse<'data, S: Span>(
	data: impl Into<Input<'data>> + Debug,
	options: Options,
) -> Result<Blocks<'data, S>, Error> {
	parse_rounds(&data.into(), options, |events, span, unmatched| {
		range::resolve(
			events,
			options.syntaxes,
			unmatched,
			&mut node::Ids::default(),
		)
		.map(|nodes| Spanned { value: nodes, span })
	})
}

/// Parse markdown content into a [`lossless`] tree, which holds every byte of `data` and writes
/// back into exactly it with its [`Display`](std::fmt::Display) implementation. Modifiers pair as they do in [`parse`], but nothing is
/// normalized.
///
/// # Errors
/// As [`parse`].
#[tracing::instrument(ret, err, level = Level::DEBUG)]
pub fn parse_lossless<'data>(
	data: impl Into<Input<'data>> + Debug,
	options: Options,
) -> Result<lossless::Node<'data>, Error> {
	let input = data.into();
	let source = range::lossless::Source {
		text: input.content,
		start: input.start,
	};
	parse_rounds(&input, options, |events, span, unmatched| {
		range::lossless::resolve(
			events,
			&span,
			source,
			options.syntaxes,
			unmatched,
			&mut node::Ids::default(),
		)
	})
}

/// Parse `input`, handing what the parse wrote, and what that spans, to `finish`.
///
/// The parse writes the message as a flat run of events, and nothing is built until it is all in:
/// modifiers are parsed as delimiters, and `finish` pairs them and builds the tree with them
/// applied; see `range`. A delimiter run that the parse could only guess at and that then matches nothing was
/// not a delimiter, so `finish` rejects it and the input is parsed again knowing that: an opener
/// read before block syntax leaves its line a paragraph, and a run straight after a detected URL
/// is the end of that URL. Each round settles at least one, and the rounds share one fuel tank.
/// Past the last, whatever is left stays where it stands.
fn parse_rounds<'data, S: Span, T>(
	input: &Input<'data>,
	options: Options,
	mut finish: impl FnMut(Events<'data, S>, S, Unmatched) -> Result<T, Vec<range::delim::Offset>>,
) -> Result<T, Error> {
	const ROUNDS: usize = 4;

	let mut unmatched_delims = FxHashSet::default();
	let mut context = Context::new(options);

	for round in 1..=ROUNDS {
		context = context.with_unmatched_delims(&unmatched_delims);
		let mut rest = *input;
		let mut events = Events::for_input(input);
		let span = match node::block::block(&mut rest, &context, &mut events) {
			Ok(span) if rest.is_empty() => span,
			Err(Fail::OutOfFuel) => return Err(Error::OutOfFuel),
			Ok(_) | Err(Fail::NoMatch) => return Err(Error::Parse { offset: rest.start }),
		};

		let unmatched = if round < ROUNDS {
			Unmatched::Reject
		} else {
			Unmatched::Text
		};
		match finish(events, span, unmatched) {
			Ok(finished) => return Ok(finished),
			Err(unmatched) => unmatched_delims.extend(unmatched),
		}
	}

	unreachable!("the last round resolves regardless")
}

#[cfg(test)]
mod test {
	use super::parse;
	use crate::context::{DEFAULT_FUEL, Options};
	use crate::error::Error;
	use crate::node::{Block, Inline};
	use crate::syntax::{Syntax, SyntaxSet};
	use crate::{
		bold, code, code_block, heading, italic, link, list, list_item, paragraph, spanned_vec,
		spoiler, text, underline,
	};
	use ntest::timeout;

	// These guard against algorithmic blowup -- quadratic backtracking on adversarial input --
	// rather than against small regressions, so the budget only has to be tight enough to catch a
	// multiple. CI runs `cargo test --release`, where the worst of them takes ~80ms, so 1s there
	// leaves better than 10x headroom. A debug build is ~15x slower and lands near the same 1s,
	// which makes the tests flap on nothing more than a busy laptop; debug gets a budget scaled to
	// match instead.

	/// Exhausting the tank fails the parse outright — the caller gets an error, not a truncated
	/// AST — and an error type that keeps the external error says so. This is the cost of setting
	/// [`Options::fuel`] too low.
	#[test]
	fn fuel_exhaustion_fails_the_parse() {
		let s = "**bold** and _italic_";

		let err = parse::<()>(
			s,
			Options {
				fuel: 1,
				..Default::default()
			},
		)
		.expect_err("one unit cannot cover a line and its inline parse");
		assert_eq!(err, Error::OutOfFuel);

		parse::<()>(s, Options::default()).expect("the same input parses with the default budget");
	}

	/// A URL that does not validate is abandoned work like any other, so every scan for one costs
	/// fuel. A run of text can hold a candidate at each scheme in it, and each one reads on to the
	/// end of the run, so a parse that counted only the inline invocation around them would let a
	/// longer run cost quadratically more for the same fuel.
	#[test]
	fn url_scans_cost_fuel() {
		let s = "https://^".repeat(400);
		let options = |fuel| Options {
			fuel,
			..Default::default()
		};

		let err = parse::<()>(&*s, options(100)).expect_err("each candidate should cost fuel");
		assert_eq!(err, Error::OutOfFuel);

		parse::<()>(&*s, options(1_000)).expect("a unit per candidate should be enough");
	}

	/// A masked link's destination is validated whole, and one written inside another is validated
	/// again when the outer one fails, so validation costs fuel by the byte rather than a unit a
	/// time.
	#[test]
	fn overlapping_masked_destinations_pay_for_each_validation() {
		let options = Options {
			syntaxes: Syntax::MaskedLink.into(),
			fuel: 100,
			..Default::default()
		};
		// 64 units' worth of URL
		let inner = format!("[inner](https://example.org/{})", "x".repeat(64 * 1024));
		parse::<()>(&*inner, options).expect("one destination fits the budget");

		// An invalid outer host makes the parser retry the inner destination.
		let nested = format!("[outer](https://^/{inner})");
		assert_eq!(parse::<()>(&*nested, options), Err(Error::OutOfFuel));
		parse::<()>(
			&*nested,
			Options {
				fuel: DEFAULT_FUEL,
				..options
			},
		)
		.expect("both attempts fit the default budget");
	}

	/// Where every nested destination closes and none is a URL, each one is validated in turn,
	/// which is quadratic in how many there are, and so is the fuel: a tenth of the default budget
	/// covers a message of them, and not a run three times as long. At a few units per destination
	/// it would.
	#[test]
	fn nested_masked_destinations_outgrow_their_fuel() {
		let nested = |n| "[](dev://x/".repeat(n) + &")".repeat(n);
		let ten_percent = Options {
			fuel: DEFAULT_FUEL / 10,
			..Default::default()
		};

		// Discord's message limit is 4000 characters.
		let s = nested(333);
		assert!(s.len() <= 4_000);
		parse::<()>(&*s, ten_percent).expect("a message fits in a tenth of the default budget");

		assert_eq!(
			parse::<()>(&*nested(1_000), ten_percent),
			Err(Error::OutOfFuel)
		);
	}

	/// A destination that never closes is not validated at all. Every `](` in a destination opens
	/// another that reads on to the same place, so without a `)` for each, nearly every opener
	/// here has most of the message as its destination. Charged for by the byte, as validation
	/// is, those would cost thousands of units; unvalidated, they cost a few units per opener.
	#[test]
	fn unclosed_masked_destinations_are_not_validated() {
		// The message limit counts characters and validation reads bytes, so the tail is 4-byte
		// characters.
		let s = "[](tel:".repeat(326) + &"\u{1D4B3}".repeat(1_717) + ")";
		assert_eq!(s.chars().count(), 4_000);

		parse::<()>(
			&*s,
			Options {
				fuel: 1_000,
				..Default::default()
			},
		)
		.expect("a few units per opener should be enough");
	}

	/// The worst 4000-character inputs the timeout tests know about stay far inside
	/// [`DEFAULT_FUEL`], which is what makes that default safe to ship. If this starts failing,
	/// a rule change has made backtracking much more expensive.
	#[test]
	fn default_fuel_covers_worst_case_message_content() {
		// Discord's message limit is 4000 characters.
		for s in [
			"__".repeat(1_000) + "x" + &"_".repeat(1_998),
			"**".repeat(1_000) + "x" + &"*".repeat(1_998),
			// every line opens a delimiter before block syntax that only the last lines close
			"**a\n__a\n~~a\n||a\n".repeat(249) + "a||\na~~\na__\na**",
			// Masked links nested in one another's destinations. They all end at the same space,
			// so the one title closes every one of them and each is validated, and fails on the
			// zero-width space, so the next one in is tried: every destination pays for the
			// 4-byte tail they share. The delimiters after the last URL each send the parse
			// through another round, which pays for all of it again.
			format!(
				"{}\u{200b}{} 't') https://a.b/c_*~~",
				"[](tel:".repeat(325),
				"\u{1D4B3}".repeat(1_700)
			),
		] {
			assert_eq!(s.chars().count(), 4_000 - 1);

			let used = (1..=5)
				.map(|n| DEFAULT_FUEL / 10 * n)
				.find(|&fuel| {
					parse::<()>(
						&*s,
						Options {
							fuel,
							..Default::default()
						},
					)
					.is_ok()
				})
				.expect("worst-case message content should fit in half the default budget");

			assert!(
				used <= DEFAULT_FUEL / 2,
				"worst-case message content used {used} of {DEFAULT_FUEL} fuel, leaving too little headroom"
			);
		}
	}

	/// Lines are what plausible content pays for, so a message of nothing but the shortest lines is
	/// the most a user can send without trying to be expensive, and it fits in a tenth of
	/// [`DEFAULT_FUEL`]. A parse that runs dry fails outright, so a default this content outgrew
	/// would stop real messages rendering.
	#[test]
	fn default_fuel_covers_line_heavy_message_content() {
		let ten_percent = Options {
			fuel: DEFAULT_FUEL / 10,
			..Default::default()
		};

		// Discord's message limit is 4000 characters.
		for s in [
			"\n".repeat(4_000),
			"a\n".repeat(2_000),
			"# h\n".repeat(1_000),
			"||a||\n".repeat(666),
		] {
			assert!(s.chars().count() <= 4_000);
			parse::<()>(&*s, ten_percent).unwrap_or_else(|err| {
				panic!("{s:.20?}… does not fit in a tenth of the default budget: {err}")
			});
		}
	}

	/// Escape sequences are independent of one another.
	///
	/// A backslash the parser cannot use as an escape -- before an ASCII alphanumeric, before
	/// whitespace, or at the very end of the input -- is literal text, and says nothing about the
	/// escapes around it. Each of those still drops its own backslash and still suppresses the
	/// delimiter it precedes, whether it comes before or after the unusable one.
	#[test]
	fn escapes_are_independent() {
		// The control: no unusable backslash anywhere.
		let s = r"a \* b \* c";
		let res = parse::<()>(s, Options::default()).expect("unable to parse");
		assert_eq!(res, spanned_vec![paragraph!(text!(r"a * b * c"))]);

		// The same escapes, followed by a backslash that cannot be used as one. The `\*` pair
		// must still suppress the italics it would otherwise open.
		for (s, expected) in [
			(r"a \* b \* c \d", r"a * b * c \d"),
			("a \\* b \\* c \\", "a * b * c \\"),
			("a \\* b \\* c \\ ", "a * b * c \\ "),
		] {
			let res = parse::<()>(s, Options::default()).expect("unable to parse");
			assert_eq!(
				res,
				spanned_vec![paragraph!(Inline::Text(expected.into()))],
				"unexpected output for {s:?}"
			);
		}

		// ...and preceded by one, which has always worked: the run restarts after it.
		let s = r"regex \d+ then \_escaped\_";
		let res = parse::<()>(s, Options::default()).expect("unable to parse");
		assert_eq!(
			res,
			spanned_vec![paragraph!(text!(r"regex \d+ then _escaped_"))]
		);
	}

	/// Every way of writing a `dev` link is a link with [`Options::dev_links`], and text without
	/// it.
	#[test]
	fn dev_links_need_their_option() {
		let without_dev = Options {
			dev_links: false,
			..Default::default()
		};

		for (s, expected) in [
			(
				"dev://branch/main",
				spanned_vec![link!("dev://branch/main")],
			),
			(
				"<dev://branch/main>",
				spanned_vec![link!(kind = Auto, "dev://branch/main")],
			),
			(
				"[branch](dev://branch/main)",
				spanned_vec![link!("dev://branch/main", [text!("branch")])],
			),
		] {
			let res = parse::<()>(s, Options::default()).expect("unable to parse");
			assert_eq!(
				res,
				spanned_vec![Block::Paragraph(expected)],
				"unexpected output for {s:?}"
			);

			let res = parse::<()>(s, without_dev).expect("unable to parse");
			assert_eq!(
				res,
				spanned_vec![paragraph!(Inline::Text(s.into()))],
				"unexpected output for {s:?} without dev links"
			);
		}
	}

	/// The option does not widen what the `dev` scheme accepts.
	#[test]
	fn dev_link_with_an_unrouted_domain_is_text() {
		let s = "dev://nonsense/foo";
		let res = parse::<()>(s, Options::default()).expect("unable to parse");
		assert_eq!(res, spanned_vec![paragraph!(Inline::Text(s.into()))]);
	}

	#[test]
	fn flattened_compound_test() {
		let s = r"**_bar_baz**";
		let res = parse::<()>(s, Options::default()).expect("unable to parse");
		assert_eq!(res, spanned_vec![paragraph!(bold!("_bar_baz"))]);
	}

	#[test]
	fn flattened_compound_test2() {
		let s = r"**baz****baab**";
		let res = parse::<()>(s, Options::default()).expect("unable to parse");
		assert_eq!(res, spanned_vec![paragraph!(bold!("bazbaab"))]);
	}

	/// Both italic syntaxes write the same node, so one delimiter nests inside the other. The
	/// inner wrapper applies nothing, so it is dropped.
	#[test]
	fn flattened_nested_italic_test() {
		for s in ["_*a*_", "*_a_*"] {
			let res = parse::<()>(s, Options::default()).expect("unable to parse");
			assert_eq!(
				res,
				spanned_vec![paragraph!(italic!("a"))],
				"unexpected output for {s:?}"
			);
		}
	}

	/// Each italic syntax is enabled on its own, and so is each that shares an opener with
	/// another.
	#[test]
	fn syntaxes_are_independent() {
		let without = |syntaxes: SyntaxSet| Options {
			syntaxes: SyntaxSet::all() - syntaxes,
			..Default::default()
		};

		for (s, disabled, expected) in [
			(
				"*a* _b_",
				Syntax::UnderscoreItalic.into(),
				spanned_vec![paragraph!(italic!("a"), text!(" _b_"))],
			),
			(
				"*a* _b_",
				Syntax::AsteriskItalic.into(),
				spanned_vec![paragraph!(text!("*a* "), italic!("b"))],
			),
			(
				"`a` ``b`c``",
				Syntax::DoubleCode.into(),
				// the second backtick opens nothing, so the first is text
				spanned_vec![paragraph!(
					code!("a"),
					text!(" `"),
					code!("b"),
					text!("c``")
				)],
			),
			(
				"<https://discord.com> https://discord.com",
				Syntax::AutoLink.into(),
				// a URL straight after `<` does not start a token, so detection leaves it too
				spanned_vec![paragraph!(
					text!("<https://discord.com> "),
					link!("https://discord.com/")
				)],
			),
			(
				"<https://discord.com> https://discord.com",
				Syntax::DetectedLink.into(),
				spanned_vec![paragraph!(
					link!(kind = Auto, "https://discord.com/"),
					text!(" https://discord.com")
				)],
			),
		] {
			let res = parse::<()>(s, without(disabled)).expect("unable to parse");
			assert_eq!(
				res, expected,
				"unexpected output for {s:?} without {disabled:?}"
			);
		}
	}

	/// With one italic syntax off, its character still writes the bold or underline: a lone
	/// delimiter is text rather than an opener the bold yields to, and a run of three spends a
	/// bold rather than an italic it cannot write.
	#[test]
	fn bold_and_underline_without_their_italic() {
		for (s, disabled, expected) in [
			(
				"***a***",
				Syntax::AsteriskItalic,
				spanned_vec![paragraph!(text!("*"), bold!("a"), text!("*"))],
			),
			(
				"**a *b* c**",
				Syntax::AsteriskItalic,
				spanned_vec![paragraph!(bold!("a *b* c"))],
			),
			(
				"**a *b**",
				Syntax::AsteriskItalic,
				spanned_vec![paragraph!(bold!("a *b"))],
			),
			(
				"*a*",
				Syntax::AsteriskItalic,
				spanned_vec![paragraph!(text!("*a*"))],
			),
			(
				"___a___",
				Syntax::UnderscoreItalic,
				spanned_vec![paragraph!(text!("_"), underline!("a"), text!("_"))],
			),
			(
				"__a _b_ c__",
				Syntax::UnderscoreItalic,
				spanned_vec![paragraph!(underline!("a _b_ c"))],
			),
			(
				"__a _b__",
				Syntax::UnderscoreItalic,
				spanned_vec![paragraph!(underline!("a _b"))],
			),
		] {
			let options = Options {
				syntaxes: SyntaxSet::all() - disabled,
				..Default::default()
			};
			let res = parse::<()>(s, options).expect("unable to parse");
			assert_eq!(
				res, expected,
				"unexpected output for {s:?} without {disabled:?}"
			);
		}
	}

	/// A nested italic that is not the sole child merges the text it was separating.
	#[test]
	fn flattened_nested_italic_merges_its_siblings_test() {
		let s = "_a *b* c_";
		let res = parse::<()>(s, Options::default()).expect("unable to parse");
		assert_eq!(res, spanned_vec![paragraph!(italic!("a b c"))]);
	}

	/// The collapse reaches through the bold in between, which loses the `_c_` that was written.
	#[test]
	fn flattened_nested_italic_through_bold_test() {
		let s = "*a **b _c_ d** e*";
		let res = parse::<()>(s, Options::default()).expect("unable to parse");
		assert_eq!(
			res,
			spanned_vec![paragraph!(italic!(
				text!("a "),
				bold!("b c d"),
				text!(" e")
			))]
		);
	}

	/// A merged node spans both halves, delimiters included -- a start/end pair cannot describe
	/// the two disjoint regions the content actually came from.
	#[test]
	fn flattened_spans_cover_both_halves() {
		use crate::span::TrackedSpan;

		let s = r"**baz****baab**";
		let res = parse::<TrackedSpan>(s, Options::default()).expect("unable to parse");

		let paragraph = &res.value[0];
		let Block::Paragraph(content) = &paragraph.value else {
			panic!("expected a paragraph, got {:?}", paragraph.value)
		};
		let bold = &content.value[0];
		let Inline::Bold(children) = &bold.value else {
			panic!("expected bold, got {:?}", bold.value)
		};

		let spans = [
			(bold.span.start, bold.span.end),
			(children.span.start, children.span.end),
			(children.value[0].span.start, children.value[0].span.end),
		];
		assert_eq!(spans, [(0, 15), (2, 13), (2, 13)]);
		assert_eq!(&s[0..15], "**baz****baab**");
		assert_eq!(&s[2..13], "baz****baab");
	}

	#[test]
	fn should_not_match_heading_inside_text() {
		let s = "there is text here with a # but it shouldn't match headings!";
		let res = parse::<()>(s, Options::default()).expect("unable to parse");
		assert_eq!(
			res,
			spanned_vec![paragraph!(
				"there is text here with a # but it shouldn't match headings!"
			)]
		);
	}

	#[test]
	fn left_arrow() {
		let s = "<";
		let res = parse::<()>(s, Options::default()).expect("unable to parse");
		assert_eq!(res, spanned_vec![paragraph!("<")]);
	}

	#[test]
	fn block_content_inside_modifier() {
		let s = "||\n# test\nstuff goes here\n```js\nconst a = '2'\n```\n||";
		let res = parse::<()>(s, Options::default()).expect("unable to parse");
		assert_eq!(
			res,
			spanned_vec![
				heading!(1, [spoiler!("test")]),
				paragraph!(spoiler!("stuff goes here")),
				paragraph!(spoiler!(code_block!(language = "js", "const a = '2'\n")))
			]
		);
	}

	/// A modifier opened mid-paragraph applies to the blocks that follow it, inside each list item.
	#[test]
	fn a_modifier_opened_mid_paragraph_covers_a_following_list() {
		let s = "foo ||\n- a\n- b||";
		let res = parse::<()>(s, Options::default()).expect("unable to parse");
		assert_eq!(
			res,
			spanned_vec![
				paragraph!("foo "),
				list!(-[
					list_item!(paragraph!(spoiler!("a"))),
					list_item!(paragraph!(spoiler!("b")))
				])
			]
		);
	}

	#[test]
	fn blocks_cannot_be_nested_in_other_blocks_via_middleman_inline_node() {
		let s = "- content ||\n# test||";
		let res = parse::<()>(s, Options::default()).expect("unable to parse");
		// the spoiler reaches from the list into the heading, but neither block holds the other
		assert_eq!(
			res,
			spanned_vec![
				list!(-[list_item!("content ")]),
				heading!(1, [spoiler!("test")])
			]
		);
	}

	/// End to end, a list written across quoted lines is a single list inside a single quote --
	/// including when it nests, and for both quote syntaxes.
	#[test]
	fn quoted_lists_are_cohesive_through_the_public_api() {
		for s in ["> - foo\n>   - bar\n> - baz", ">>> - foo\n  - bar\n- baz"] {
			let res = parse::<()>(s, Options::default()).expect("unable to parse");
			assert_eq!(
				res,
				spanned_vec![Block::Quote(spanned_vec![list!(-[
					list_item![paragraph!("foo"), list!(-[list_item!("bar")])],
					list_item!("baz")
				])])],
				"unexpected output for {s:?}"
			);
		}
	}

	#[test]
	#[cfg_attr(debug_assertions, timeout(3000))]
	#[cfg_attr(not(debug_assertions), timeout(1000))]
	fn single_repeats() {
		for c in [
			"\t", " ", "!", "\"", "#", "$", "%", "\'", "(", ")", "*", "+", ",", "-", ".", "/", ":",
			";", "<", "=", ">", "?", "@", "[", "\\", "]", "^", "_", "`", "{", "|", "}", "~",
		] {
			let s = c.repeat(2_000);
			// Checking for timeouts
			let _ = parse::<()>(&*s, Options::default()).expect("unable to parse");
		}
	}

	#[test]
	#[cfg_attr(debug_assertions, timeout(3000))]
	#[cfg_attr(not(debug_assertions), timeout(1000))]
	fn pair_repeats_matched() {
		let opens = ["(", "<", "[", "{", "~~", "_", "__", "*", "**", "<", "<:"];
		let closes = [")", ">", "]", "}", "~~", "_", "__", "*", "**", ":/", ":>"];
		for (i, open_c) in opens.iter().enumerate() {
			let close_c = closes[i];
			// Checking for timeouts when there are equal opens and closes
			let open_s = open_c.repeat(2_000);
			let close_s = close_c.repeat(2_000);
			let s = open_s + "x" + &close_s;
			let _ = parse::<()>(&*s, Options::default()).expect("unable to parse");
		}
	}

	/// Runs where every delimiter could both open and close, where the pairing has to choose
	/// between an italic and a bold at each one, plus deep alternating nesting, which every pass
	/// over the rebuilt tree recurses through.
	#[test]
	#[cfg_attr(debug_assertions, timeout(3000))]
	#[cfg_attr(not(debug_assertions), timeout(1000))]
	fn overlapping_delimiter_repeats() {
		let mut nested = String::new();
		for i in 0..500 {
			nested.push_str(if i % 2 == 0 { "*" } else { "**" });
			nested.push('x');
		}
		for i in (0..500).rev() {
			nested.push_str(if i % 2 == 0 { "*" } else { "**" });
		}

		for s in [
			"*".to_owned() + &"**".repeat(1_300),
			"_".to_owned() + &"__".repeat(1_300),
			"*x".repeat(1_000) + &"*".repeat(2_000),
			"_x".repeat(1_000) + &"_".repeat(2_000),
			"*a **b** ".repeat(440),
			nested,
		] {
			let _ = parse::<()>(&*s, Options::default()).expect("unable to parse");
		}
	}

	/// Lines that each open a delimiter before block syntax, only some of which anything closes:
	/// every unmatched one costs a parse without it.
	///
	/// Each input is about the 4000 character message limit.
	#[test]
	#[cfg_attr(debug_assertions, timeout(3000))]
	#[cfg_attr(not(debug_assertions), timeout(1000))]
	fn opener_before_block_repeats() {
		for s in [
			"*a\n_a\n".repeat(660) + "a_\na*",
			"**a\n__a\n~~a\n||a\n".repeat(235) + "a||\na~~\na__\na**",
			"*1. a\n".repeat(660) + "a*",
		] {
			let _ = parse::<()>(&*s, Options::default()).expect("unable to parse");
		}
	}

	/// As [`opener_before_block_repeats`], for other line shapes, plus pairs that would nest far
	/// deeper than anything written by hand.
	#[test]
	#[cfg_attr(debug_assertions, timeout(3000))]
	#[cfg_attr(not(debug_assertions), timeout(1000))]
	fn delimiter_line_repeats() {
		for s in [
			"***a\n___a\n".repeat(400),
			"*a\n".repeat(1_300),
			"*- a\n".repeat(1_000) + "*",
			"> *a\n".repeat(800) + "> a*",
			"*_".repeat(1_000) + "x" + &"_*".repeat(1_000),
			"**".repeat(1_000) + "x" + &"*".repeat(1_998),
		] {
			let _ = parse::<()>(&*s, Options::default()).expect("unable to parse");
		}
	}

	/// Closers that each find an opener they cannot pair with, under many openers of another
	/// character. Far past the message limit, so a search per closer shows; only release builds are
	/// fast enough for a size that does.
	#[test]
	#[cfg_attr(debug_assertions, timeout(3000))]
	#[cfg_attr(not(debug_assertions), timeout(1000))]
	fn refused_pairs_repeat() {
		let n = if cfg!(debug_assertions) {
			16_000
		} else {
			64_000
		};
		let s = "*a ".to_string() + &"_ ".repeat(n) + &"* ".repeat(n);
		let options = Options {
			syntaxes: SyntaxSet::all() - Syntax::ITALIC,
			..Default::default()
		};
		let _ = parse::<()>(&*s, options).expect("unable to parse");
	}

	#[test]
	#[cfg_attr(debug_assertions, timeout(3000))]
	#[cfg_attr(not(debug_assertions), timeout(1000))]
	fn pair_repeats_partially_matched() {
		let opens = ["(", "<", "[", "{", "~~", "_", "__", "*", "**", "<", "<:"];
		let closes = [")", ">", "]", "}", "~~", "_", "__", "*", "**", ":/", ":>"];
		for (i, open_c) in opens.iter().enumerate() {
			let close_c = closes[i];
			// Checking for timeouts if there's more opens than closes
			let open_s = open_c.repeat(2_000);
			let close_s = close_c.repeat(1_000);
			let s = open_s + "x" + &close_s;
			let _ = parse::<()>(&*s, Options::default()).expect("unable to parse");
		}
		for (i, open_c) in opens.iter().enumerate() {
			let close_c = closes[i];
			// Checking for timeouts if there's more closes than opens
			let open_s = open_c.repeat(1_000);
			let close_s = close_c.repeat(2_000);
			let s = open_s + "x" + &close_s;
			let _ = parse::<()>(&*s, Options::default()).expect("unable to parse");
		}
	}

	#[test]
	#[cfg_attr(debug_assertions, timeout(3000))]
	#[cfg_attr(not(debug_assertions), timeout(1000))]
	fn bracket_paren_repeats() {
		// Pure "](" — no '[' start, each position fails the first-byte check in O(1)
		let s = "](".repeat(2_000);
		let _ = parse::<()>(&*s, Options::default()).expect("unable to parse");

		// One '[' followed by many "](" — balanced scan finds span_len=2, one link attempt
		let s = "[".to_string() + &"](".repeat(2_000);
		let _ = parse::<()>(&*s, Options::default()).expect("unable to parse");

		// Many '[' then many "](" — each '[' position does O(n) balanced scan, one link attempt
		let s = "[".repeat(2_000) + &"](".repeat(2_000);
		let _ = parse::<()>(&*s, Options::default()).expect("unable to parse");
	}

	/// A `(` in a link that never closes used to be retried by every group around it, each of
	/// which re-scanned every level inside it: 25 of them took ~0.8s. Fuel did not bound this,
	/// since a scan only costs one unit however much it backtracks inside. Nesting this deep also
	/// overflows the stack of a scan that recurses into each group.
	///
	/// An autolink reaches the same scan: a `>` anywhere in the input lets one be tried at each
	/// `<`, whose URL is scanned whether or not it has a scheme.
	#[test]
	#[cfg_attr(debug_assertions, timeout(3000))]
	#[cfg_attr(not(debug_assertions), timeout(1000))]
	fn unclosed_link_paren_repeats() {
		// Discord's message limit is 4000 characters.
		for s in [
			"https://a.b/".to_string() + &"(".repeat(3_985) + "x",
			"https://a.b/".to_string() + &"(".repeat(3_985) + "x](",
			"https://a.b/".to_string() + &"(a".repeat(1_990),
			// every group closes but the innermost holds a space, which ends the link
			"https://a.b/".to_string() + &"(".repeat(1_990) + "x y" + &")".repeat(1_990),
			"https://a.b/".to_string() + &"(()".repeat(1_329),
			"<https://a.b/".to_string() + &"(".repeat(3_985) + ">",
			"[a](https://a.b/".to_string() + &"(".repeat(3_980) + ")",
			// a masked link at every `[`, each with the whole run of groups as its URL
			"[".repeat(999) + &"x](".repeat(1_000) + ")",
			"a>b<".to_string() + &"(".repeat(3_990),
			"a>b<".to_string() + &"@(".repeat(1_995),
		] {
			assert!(s.len() <= 4_000);
			let _ = parse::<()>(&*s, Options::default()).expect("unable to parse");
		}
	}

	/// Every `](` inside a masked link's destination opens a destination of its own, which reads on
	/// to wherever the outer one ends. A run of openers therefore used to scan, and then validate,
	/// most of the input at each one: 84ms for a 4000-character run of `[](` in a release build,
	/// and quadratic from there, so these runs are several times the message limit to show it.
	///
	/// A destination that cannot begin a URL is now turned away before it is scanned, a scan
	/// shares where it ended with the destinations inside it, and a link that does not close is
	/// never validated. Whether it closes is shared too: one of these has a title that never
	/// ends, which every opener before it would otherwise read to the end of the input.
	///
	/// The last nests the other way round, as `[[](tel:](tel:`: the innermost destination is
	/// tried first and each one after it holds the ones already read, so a scan shares its end
	/// with the destinations around it as well. It has a long tail, which every destination
	/// reads.
	#[test]
	#[cfg_attr(debug_assertions, timeout(3000))]
	#[cfg_attr(not(debug_assertions), timeout(1000))]
	fn masked_destination_repeats() {
		for s in [
			"[](".repeat(6_666) + ")",
			// a scheme gets each destination past the first check
			"[](tel:".repeat(5_000) + ")",
			// so does a schemaless domain
			"[](discord.gg/".repeat(4_000) + ")",
			// the run ends at a space, which could begin a title but does not
			"[](tel:".repeat(5_000) + " )",
			"[](tel:".repeat(5_000) + " \"t)",
			"[](tel:".repeat(10_000) + "1 \"" + &"x".repeat(400_000) + ")",
			"[".repeat(1_000) + &"](tel:".repeat(1_000) + &"\u{1D4B3}".repeat(100_000) + " )",
		] {
			let _ = parse::<()>(&*s, Options::default()).expect("unable to parse");
		}
	}

	/// Inside a masked link's text a `[` begins a bracket pair, which is skipped whole. Every `[`
	/// in a run of them is tried as a masked link, whose text begins with the pair the next one
	/// opens, and each used to look for where that pair closes on its own: to its `]` far past
	/// the rest of the run, or to the end of the input when it has none. That was 33ms for a
	/// 4000-character run in a release build and 3.9s for the first of these. The pairs of the
	/// whole input are now matched once.
	#[test]
	#[cfg_attr(debug_assertions, timeout(3000))]
	#[cfg_attr(not(debug_assertions), timeout(1000))]
	fn bracket_pair_repeats() {
		let link = "[a](tel:1)";
		for s in [
			"[".repeat(30_000) + link + &"]".repeat(30_000),
			// no pair closes, so each one read to the end
			"[".repeat(30_000) + link,
			// lines of a list and of a quote share the one reading
			"- [[a\n".repeat(5_000) + link,
			"> [[a\n".repeat(5_000) + link,
		] {
			let _ = parse::<()>(&*s, Options::default()).expect("unable to parse");
		}
	}

	/// Link detection in plain text, and the guard on a masked link's text, read every URL
	/// candidate in a run. Each candidate here fails, and each one used to be scanned to the end
	/// of its run and handed whole to the URL parser, which made a run of them quadratic: ~0.7s
	/// for each 63k-character run in a release build. Far past the message limit, so as in
	/// [`refused_pairs_repeat`], only release builds are fast enough for a size that shows it.
	/// Every candidate is now decided by its authority or the first `\` in its path.
	///
	/// Masked links nested within the message limit, each level with a link segment, once ran the
	/// guard over the same candidates at every level, which made the same runs cubic.
	#[test]
	#[cfg_attr(debug_assertions, timeout(3000))]
	#[cfg_attr(not(debug_assertions), timeout(1000))]
	fn url_candidate_repeats() {
		let n = if cfg!(debug_assertions) { 1_000 } else { 4_000 };
		for candidate in [
			// a host the URL parser turns down
			"https://^",
			// a scheme that needs `dev_links`
			"dev://a/",
			// a backslash that ends the authority, or one later in the path
			"https://a\\",
			"https://a/\\",
			// a schemaless host with a port
			"discord.gg:1/",
		] {
			let run = candidate.repeat(n);
			let nested = "[".repeat(150)
				+ &candidate.repeat(2_000 / candidate.len())
				+ &"](http://a)".repeat(150);
			for s in [run.clone(), format!("[{run}](http://a)"), nested] {
				let _ = parse::<()>(&*s, Options::default()).expect("unable to parse");
			}
		}
	}

	/// An escape the text parser does not recognise used to abort the whole text run, which the
	/// inline parser then retried one character further along, rescanning to the same backslash
	/// every time. A 4 KiB run took over three seconds; these are ~1ms each.
	#[test]
	#[cfg_attr(debug_assertions, timeout(3000))]
	#[cfg_attr(not(debug_assertions), timeout(1000))]
	fn unrecognised_escape_repeats() {
		// A backslash at the end of the input, which nom's `escaped_transform` rejected outright.
		let s = "x".repeat(4_000) + "\\";
		let _ = parse::<()>(&*s, Options::default()).expect("unable to parse");

		// A backslash before a character that cannot be escaped.
		for tail in ["\\y", "\\ ", "\\\n"] {
			let s = "x".repeat(4_000) + tail;
			let _ = parse::<()>(&*s, Options::default()).expect("unable to parse");
		}

		// Many unrecognised escapes, each one ending a run the next has to rescan.
		let s = "x".repeat(20) + "\\y";
		let s = s.repeat(200);
		let _ = parse::<()>(&*s, Options::default()).expect("unable to parse");
	}
}
