//! Unicode emoji parsing.
//!
//! This matches emoji sequences from [`discord_emoji`].

use discord_emoji::{CODE_POINT_STARTS, CODE_POINTS, EMOJI_FIRST_CHARS, MAX_CODE_POINT_LEN};
use icu_properties::{CodePointSetData, CodePointSetDataBorrowed, props::Emoji};

use crate::{
	Input,
	bytes::{BitSet, ByteSet, words_for_bits},
	error::{Fail, PResult},
	span::Trace,
};

const EMOJI: CodePointSetDataBorrowed = CodePointSetData::new::<Emoji>();

/// One bit per block of 64 Unicode code points. Most blocks contain no emoji
/// starters, so we can skip the [`EMOJI`] range search for most non-ASCII text.
struct EmojiBlocks(BitSet<{ words_for_bits(BLOCK_COUNT) }>);

const BLOCK_SIZE: usize = 64;
const BLOCK_COUNT: usize = char::MAX as usize / BLOCK_SIZE + 1;

impl EmojiBlocks {
	const fn new() -> Self {
		let mut blocks = BitSet::new();
		let mut chars = EMOJI_FIRST_CHARS;
		while let Some((&ch, rest)) = chars.split_first() {
			if !ch.is_ascii() {
				blocks.insert(ch as usize / BLOCK_SIZE);
			}
			chars = rest;
		}
		Self(blocks)
	}

	/// Whether `ch` is an `Emoji=Yes` code point that an emoji could begin with.
	fn contains(&self, ch: char) -> bool {
		self.0.contains(ch as usize / BLOCK_SIZE) && EMOJI.contains(ch)
	}
}

static EMOJI_BLOCKS: EmojiBlocks = EmojiBlocks::new();

/// The `Emoji=Yes` code points below `0x80`: `#`, `*` and the digits.
const ASCII_EMOJI: u128 = (1 << b'#') | (1 << b'*') | (0x3FF << b'0');

/// Whether `input` begins with a code point that can start an emoji sequence.
///
/// Empty input does not start with an emoji.
fn starts_with_emoji(input: &str) -> bool {
	if let Some(&first) = input.as_bytes().first()
		&& first.is_ascii()
	{
		ASCII_EMOJI & (1 << first) != 0
	} else {
		input
			.chars()
			.next()
			.is_some_and(|ch| EMOJI_BLOCKS.contains(ch))
	}
}

/// Whether an emoji can begin with `byte`: an ASCII emoji, or the lead byte of any other code
/// point.
#[must_use]
pub fn may_start_with(byte: u8) -> bool {
	!byte.is_ascii() || ASCII_EMOJI & (1 << byte) != 0
}

// An emoji that begins in ASCII carries on outside it, which [`may_begin`] turns a position away
// by.
const _: () = {
	let mut index = 0;
	while index < CODE_POINT_STARTS.len() {
		let [first, second] = CODE_POINT_STARTS[index];
		assert!(
			!(first.is_ascii() && second.is_ascii()),
			"an emoji begins with two ASCII bytes"
		);
		index += 1;
	}
};

/// Whether an emoji can begin `bytes`, going by its first two: the lead byte of a code point
/// outside ASCII, or an ASCII emoji and then one. `#`, `*` and the digits are everywhere in text
/// and nearly never a keycap, so this saves looking each of them up.
#[must_use]
pub fn may_begin(bytes: &[u8]) -> bool {
	match bytes {
		[first, ..] if !first.is_ascii() => true,
		[first, second, ..] => ASCII_EMOJI & (1 << first) != 0 && !second.is_ascii(),
		_ => false,
	}
}

/// Add the bytes that a run of text has to stop at for the emoji in it to be found to `bytes`.
///
/// An emoji that begins outside ASCII is found at its lead byte. One that begins with `#`, `*` or
/// a digit is a keycap, and those are everywhere in text without being one, so it is found at the
/// lead byte of its second code point instead, which is never ASCII: text checks the character
/// before that byte with [`begins`]. The ASCII character itself is only added for an emoji that
/// has no such second code point, and there are none.
pub fn insert_stop_bytes(bytes: &mut ByteSet) {
	for [first, second] in CODE_POINT_STARTS {
		bytes.insert(if first.is_ascii() && !second.is_ascii() {
			second
		} else {
			first
		});
	}
}

/// Whether [`emoji`] parses at the start of `text`.
#[must_use]
pub fn begins(text: &str) -> bool {
	may_begin(text.as_bytes()) && starts_with_emoji(text) && longest_code_point(text).is_some()
}

/// The length of the longest prefix of `text` that is all characters outside ASCII which begin
/// no emoji.
///
/// The bytes [`insert_stop_bytes`] adds are lead bytes, and most characters that begin with one
/// are not emoji at all: every kana shares its lead byte with a handful of emoji.
#[must_use]
pub fn other_script_len(text: &str) -> usize {
	text.char_indices()
		.find(|&(_, ch)| ch.is_ascii() || EMOJI_BLOCKS.contains(ch))
		.map_or(text.len(), |(at, _)| at)
}

/// Parse an emoji.
///
/// The produced value is guaranteed to be a valid emoji, based on [`discord_emoji`].
///
/// # Errors
/// If the content does not begin with a Unicode emoji.
#[tracing::instrument(name = "emoji_parser", level = "trace", skip_all, fields(ok, output))]
pub fn emoji<'data>(input: &mut Input<'data>) -> PResult<&'data str> {
	if !may_begin(input.as_bytes()) || !starts_with_emoji(input) {
		return Err(Fail::NoMatch);
	}

	let end = longest_code_point(input.content).ok_or(Fail::NoMatch)?;
	Ok(input.advance(end)).trace()
}

/// The length of the longest prefix of `content` in [`CODE_POINTS`].
///
/// Only the first code point of a sequence can be ASCII (`#`, `*` and the digits of a keycap), so
/// the search stops at the first ASCII code point after it, which ends nearly every emoji in prose
/// after a single lookup.
fn longest_code_point(content: &str) -> Option<usize> {
	let mut longest = None;
	for (start, ch) in content.char_indices() {
		let end = start + ch.len_utf8();
		if end > MAX_CODE_POINT_LEN || (start > 0 && ch.is_ascii()) {
			break;
		}
		if CODE_POINTS.contains(&content[..end]) {
			longest = Some(end);
		}
	}
	longest
}

#[cfg(test)]
mod test {
	use std::{
		fs::File,
		io::{self, BufRead, BufReader},
	};

	use discord_emoji::CODE_POINTS;

	use crate::test_utils::run;

	use super::{EMOJI, emoji, starts_with_emoji};

	/// Text stops for every emoji: at its lead byte, or at the lead byte of its second code
	/// point if it begins with an ASCII one, which is then the only one before that byte.
	#[test]
	fn stop_bytes_find_every_emoji() {
		let mut stops = crate::bytes::ByteSet::default();
		super::insert_stop_bytes(&mut stops);

		for code_point in &CODE_POINTS {
			let mut chars = code_point.char_indices();
			let (_, first) = chars.next().expect("an emoji is not empty");
			let stop = if first.is_ascii() {
				let (second, _) = chars.next().expect("an ASCII character is not an emoji");
				assert_eq!(second, 1, "{code_point:?}");
				second
			} else {
				0
			};
			assert!(
				stops.contains(code_point.as_bytes()[stop]),
				"{code_point:?} does not stop text at {stop}"
			);
		}
	}

	/// The blocks hold every character outside ASCII that an emoji begins with, so they turn
	/// away nothing the property and the emoji themselves would not.
	#[test]
	fn blocks_hold_every_emoji() {
		for code_point in &CODE_POINTS {
			let first = code_point.chars().next().expect("an emoji is not empty");
			if !first.is_ascii() {
				assert_eq!(
					super::EMOJI_BLOCKS.contains(first),
					EMOJI.contains(first),
					"{code_point:?}"
				);
			}
		}
		for ch in '\u{80}'..=char::MAX {
			assert!(
				!super::EMOJI_BLOCKS.contains(ch) || EMOJI.contains(ch),
				"{ch:?}"
			);
		}
		// and they tell the kana from the emoji that share their lead byte
		assert!(!super::EMOJI_BLOCKS.contains('か'));
		assert!(super::EMOJI_BLOCKS.contains('\u{3030}'));
	}

	#[test]
	fn ascii_bitmap_matches_the_emoji_property() {
		for byte in 0..0x80u8 {
			let ch = char::from(byte);
			assert_eq!(
				starts_with_emoji(&ch.to_string()),
				EMOJI.contains(ch),
				"{ch:?} (U+{byte:04X})"
			);
		}
	}

	#[test]
	fn only_the_first_code_point_is_ascii() {
		for code_point in &CODE_POINTS {
			assert!(
				!code_point.chars().skip(1).any(|ch| ch.is_ascii()),
				"{code_point:?}"
			);
		}
	}

	#[derive(Debug)]
	struct Case {
		code_points: String,
		status: String,
	}

	fn parse_test_data() -> impl Iterator<Item = Result<Case, io::Error>> {
		let file = File::open("src/node/inline/emoji/emoji-test.txt")
			.expect("test data should be present");
		let reader = BufReader::new(file);
		reader.lines().filter_map(|line| match line {
			Ok(str) if str.starts_with('#') || str.is_empty() => None,
			Ok(str) => {
				let (code_points, status) = str.split_once(';').unwrap();
				let code_points = code_points
					.split_whitespace()
					.map(|code_point| {
						char::from_u32(u32::from_str_radix(code_point, 16).unwrap()).unwrap()
					})
					.collect::<String>();
				let status = status.split_once('#').unwrap().0.trim().to_string();
				Some(Ok(Case {
					code_points,
					status,
				}))
			}
			Err(e) => Some(Err(e)),
		})
	}

	#[test]
	fn verify_test_data() {
		let cases = parse_test_data();
		for case in cases {
			let case = case.unwrap();

			if case.status != "fully-qualified" {
				continue;
			}

			let (rem, res) = run(&case.code_points, emoji).expect("unable to parse");
			assert_eq!(
				rem,
				"",
				"input {case:?} chars: {}",
				case.code_points.chars().count()
			);
			assert_eq!(res, case.code_points, "input {case:?}");
		}
	}
}
