//! `http` and `https` URLs that the URL parser takes as they are written.

use crate::Href;

/// A byte the URL parser copies into a special URL's path unchanged, without a syntax violation.
const PATH: u8 = 1 << 0;
/// A byte it copies into a special URL's query that way. The query encodes `'`.
const QUERY: u8 = 1 << 1;
/// A byte it copies into a fragment that way.
const FRAGMENT: u8 = 1 << 2;
/// A byte of a [`PlainUrl`]'s host label.
const LABEL: u8 = 1 << 3;

/// What each byte may be in a [`PlainUrl`]. Anything outside ASCII is none of these.
///
/// These are narrower than what the parser accepts without changing it: they only have to be
/// what it is plainly sure to, since anything else is left to the parser.
static CLASSES: [u8; 256] = {
	let mut classes = [0; 256];
	let mut byte: u8 = 0;
	while byte < 0x80 {
		let path = byte.is_ascii_alphanumeric()
			|| matches!(
				byte,
				b'-' | b'.'
					| b'_'
					| b'~'
					| b'!'
					| b'$'
					| b'&'
					| b'\''
					| b'('
					| b')'
					| b'*'
					| b'+'
					| b','
					| b';'
					| b'='
					| b':'
					| b'@'
					| b'/'
					| b'%'
			);
		let mut class = 0;
		if path {
			class |= PATH | FRAGMENT;
			if byte != b'\'' {
				class |= QUERY;
			}
		}
		if byte == b'?' {
			class |= QUERY | FRAGMENT;
		}
		if byte.is_ascii_lowercase() || byte.is_ascii_digit() || byte == b'-' {
			class |= LABEL;
		}
		classes[byte as usize] = class;
		byte += 1;
	}
	classes
};

/// Whether `byte` is in `class`.
fn is(byte: u8, class: u8) -> bool {
	CLASSES[usize::from(byte)] & class != 0
}

/// An `http` or `https` URL that the URL parser takes as it is written, so that its
/// serialization, its [`Href`], is that text, but for the `/` the parser gives an empty path.
///
/// That is:
///
/// - the scheme, written in lowercase with its `://`, or not written at all for
///   [`PlainUrl::https_implied`];
/// - a host that is plainly a domain name: labels of lowercase letters, digits and `-`, none empty,
///   none beginning with `xn--`, the last beginning with a letter. The parser would decode a
///   Punycode label, read a last label that is a number as an IPv4 address, and lowercase the rest.
///   Credentials and a port can't be written in a host like that;
/// - a path, query and fragment made of bytes the parser copies into each unchanged, with every `%`
///   beginning an escape, and with no `.` or `..` segment for the parser to resolve, nor any
///   `%2e`, which it would resolve as `.`.
///
/// Anything else is left to the parser, which is what decides any URL this does not.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct PlainUrl<'a> {
	/// `http` or `https`.
	scheme: &'static str,
	/// Everything after the scheme's `://`, or all of the text if it had no scheme.
	rest: &'a str,
	/// Where the host ends in [`Self::rest`].
	host_end: usize,
	/// Where the path ends in [`Self::rest`].
	path_end: usize,
}

impl<'a> PlainUrl<'a> {
	/// Read `text` as a URL that begins with its scheme.
	#[must_use]
	pub fn parse(text: &'a str) -> Option<Self> {
		if let Some(rest) = text.strip_prefix("https://") {
			Self::read("https", rest)
		} else if let Some(rest) = text.strip_prefix("http://") {
			Self::read("http", rest)
		} else {
			None
		}
	}

	/// Read `text`, written without a scheme, as the `https` URL `https://{text}`.
	#[must_use]
	pub fn https_implied(text: &'a str) -> Option<Self> {
		Self::read("https", text)
	}

	/// Read `rest`, everything after the `://` of `scheme`.
	fn read(scheme: &'static str, rest: &'a str) -> Option<Self> {
		let bytes = rest.as_bytes();

		let mut at = 0;
		let mut label_start = 0;
		let host_end = loop {
			match bytes.get(at).copied() {
				Some(byte) if is(byte, LABEL) => at += 1,
				end @ (Some(b'.' | b'/' | b'?' | b'#') | None) => {
					let label = &bytes[label_start..at];
					if label.is_empty() || label.starts_with(b"xn--") {
						return None;
					}
					if end != Some(b'.') {
						if !label[0].is_ascii_lowercase() {
							return None;
						}
						break at;
					}
					at += 1;
					label_start = at;
				}
				Some(_) => return None,
			}
		};

		let is_dot_segment = |segment: &[u8]| matches!(segment, b"." | b"..");
		let mut segment_start = at;
		while let Some(&byte) = bytes.get(at) {
			match byte {
				b'?' | b'#' => break,
				b'%' if !escapes(bytes, at)
					|| (bytes[at + 1] == b'2' && bytes[at + 2].eq_ignore_ascii_case(&b'e')) =>
				{
					return None;
				}
				b'/' => {
					if is_dot_segment(&bytes[segment_start..at]) {
						return None;
					}
					segment_start = at + 1;
				}
				_ if !is(byte, PATH) => return None,
				_ => {}
			}
			at += 1;
		}
		if is_dot_segment(&bytes[segment_start..at]) {
			return None;
		}
		let path_end = at;

		if bytes.get(at) == Some(&b'?') {
			at += 1;
			while let Some(&byte) = bytes.get(at) {
				if byte == b'#' {
					break;
				}
				if !is(byte, QUERY) || (byte == b'%' && !escapes(bytes, at)) {
					return None;
				}
				at += 1;
			}
		}
		if bytes.get(at) == Some(&b'#') {
			at += 1;
			while let Some(&byte) = bytes.get(at) {
				if !is(byte, FRAGMENT) || (byte == b'%' && !escapes(bytes, at)) {
					return None;
				}
				at += 1;
			}
		}

		Some(Self {
			scheme,
			rest,
			host_end,
			path_end,
		})
	}

	/// The scheme, `http` or `https`.
	#[must_use]
	pub fn scheme(&self) -> &'static str {
		self.scheme
	}

	/// The host, as [`url::Url::host_str`] gives it.
	#[must_use]
	pub fn host(&self) -> &'a str {
		&self.rest[..self.host_end]
	}

	/// The path, as [`url::Url::path`] gives it: `/` if none was written.
	#[must_use]
	pub fn path(&self) -> &'a str {
		match &self.rest[self.host_end..self.path_end] {
			"" => "/",
			path => path,
		}
	}

	/// The serialization the URL parser gives this URL.
	#[must_use]
	pub fn href(&self) -> Href {
		let (authority, tail) = self.rest.split_at(self.host_end);
		let slash = if self.path_end == self.host_end {
			"/"
		} else {
			""
		};

		let mut href =
			String::with_capacity(self.scheme.len() + "://".len() + self.rest.len() + slash.len());
		href.push_str(self.scheme);
		href.push_str("://");
		href.push_str(authority);
		href.push_str(slash);
		href.push_str(tail);
		Href(href.into_boxed_str())
	}
}

/// Whether the `%` at `bytes[at]` begins an escape, with two hex digits after it.
fn escapes(bytes: &[u8], at: usize) -> bool {
	matches!(
		bytes.get(at + 1..at + 3),
		Some([high, low]) if high.is_ascii_hexdigit() && low.is_ascii_hexdigit()
	)
}

#[cfg(test)]
mod test {
	use std::cell::Cell;

	use url::{SyntaxViolation, Url};

	use super::PlainUrl;

	/// `text` as the URL parser reads it, if it reads it without one of the syntax violations
	/// that Discord Markdown turns a link away for.
	fn parse(text: &str) -> Option<Url> {
		let violated = Cell::new(false);
		Url::options()
			.syntax_violation_callback(Some(&|violation| {
				if matches!(
					violation,
					SyntaxViolation::ExpectedDoubleSlash
						| SyntaxViolation::Backslash
						| SyntaxViolation::TabOrNewlineIgnored
				) {
					violated.set(true);
				}
			}))
			.parse(text)
			.ok()
			.filter(|_| !violated.get())
	}

	/// That `plain`, read from `text`, is what the URL parser reads `text` as.
	fn assert_parses_alike(plain: &PlainUrl, text: &str) {
		let url = parse(text).unwrap_or_else(|| panic!("{text:?} is not a URL"));
		assert_eq!(plain.href(), url.as_str(), "{text:?}");
		assert_eq!(plain.scheme(), url.scheme(), "{text:?}");
		assert_eq!(Some(plain.host()), url.domain(), "{text:?}");
		assert_eq!(plain.path(), url.path(), "{text:?}");
		assert_eq!(url.port(), None, "{text:?}");
		assert_eq!(url.username(), "", "{text:?}");
		assert_eq!(url.password(), None, "{text:?}");
	}

	/// Check both readings of `text` against the parser, returning how many were plain.
	fn check(text: &str) -> usize {
		let mut plain = 0;
		if let Some(url) = PlainUrl::parse(text) {
			assert_parses_alike(&url, text);
			plain += 1;
		}
		if let Some(url) = PlainUrl::https_implied(text) {
			assert_parses_alike(&url, &format!("https://{text}"));
			plain += 1;
		}
		plain
	}

	#[test]
	fn reads_links_as_written() {
		for text in [
			"https://discord.com",
			"https://discord.com/",
			"http://discord.com/build",
			"https://discord.com/developers/docs/change-log#june-27-2024-api-updates",
			"https://en.wikipedia.org/wiki/Endemic_(epidemiology)",
			"https://google.com/search?q=cat(s)",
			"https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=1s",
			"https://a.b?c",
			"https://a.b#c",
			"https://a-.b/%20/~x/@y:z;w=v,u+t*s!r$q&p'o",
			"https://a.b/..a/a../.../?..#..",
		] {
			let url = PlainUrl::parse(text).unwrap_or_else(|| panic!("{text:?} is plain"));
			assert_parses_alike(&url, text);
		}
		for text in [
			"discord.gg/abc",
			"www.discord.com/channels/1/2",
			"discord.com",
		] {
			let url = PlainUrl::https_implied(text).unwrap_or_else(|| panic!("{text:?} is plain"));
			assert_parses_alike(&url, &format!("https://{text}"));
		}
	}

	/// The empty path gets its `/` wherever the query or fragment begins.
	#[test]
	fn gives_an_empty_path_its_slash() {
		for (text, href) in [
			("https://a.b", "https://a.b/"),
			("https://a.b?c", "https://a.b/?c"),
			("https://a.b#c", "https://a.b/#c"),
		] {
			let url = PlainUrl::parse(text).unwrap();
			assert_eq!(url.href(), href);
			assert_eq!(url.path(), "/");
		}
	}

	/// Each of these the parser changes, rejects, or reads with a violation, so it is left to it.
	#[test]
	fn leaves_the_rest_to_the_parser() {
		for text in [
			"HTTPS://a.b",
			"https://A.b",
			"https:/a.b",
			"https:///a.b",
			"https://a.b.",
			"https://a..b",
			"https://.a.b",
			"https://a.1",
			"https://1.2.3.4",
			"https://a.0x1f",
			"https://[::1]",
			"https://xn--nxasmq6b.com",
			"https://a.xn--p1ai",
			"https://a:1",
			"https://a.b:443/",
			"https://u@a.b",
			"https://u:p@a.b",
			"https://%61.b",
			"https://ä.b",
			"https://a.b\\c",
			"https://a.b/c\\d",
			"https://a.b/./c",
			"https://a.b/../c",
			"https://a.b/c/.",
			"https://a.b/c/..",
			"https://a.b/%2e/c",
			"https://a.b/%2E%2E/c",
			"https://a.b/%zz",
			"https://a.b/%2",
			"https://a.b/ c",
			"https://a.b/\"",
			"https://a.b/<>",
			"https://a.b/{}",
			"https://a.b/|^`",
			"https://a.b/[]",
			"https://a.b/ä",
			"https://a.b?'",
			"https://a.b?%zz",
			"https://a.b#%zz",
			"https://a.b#c#d",
			"https://a.b/\tc",
			"https://a.b/\nc",
			"ftp://a.b",
			"dev://branch",
			"discord://a.b",
		] {
			assert_eq!(PlainUrl::parse(text), None, "{text:?}");
		}
		assert_eq!(PlainUrl::https_implied(""), None);
		assert_eq!(PlainUrl::https_implied("/a"), None);
	}

	/// Mutate URL-shaped text at random, and check that the parser reads everything taken as
	/// plain exactly as [`PlainUrl`] does.
	///
	/// This is what keeps [`PlainUrl`] honest: it only stands in for the parser so long as it
	/// never reads a URL differently.
	#[test]
	fn agrees_with_the_url_parser() {
		const SEEDS: [&str; 10] = [
			"https://",
			"http://",
			"https://a.b",
			"http://discord.com/",
			"https://x.co/a?b#c",
			"https://xn--a.b/",
			"https://1.2.3.4/",
			"discord.gg/",
			"a.b",
			"https://a.b/%2e/",
		];
		/// Bytes the mutations favour, beside every printable ASCII byte and a few beyond.
		const FAVOURED: &[u8] = b"/.%?#:@\\abz09-xn2eE";
		const CASES: usize = if cfg!(debug_assertions) {
			1_000_000
		} else {
			10_000_000
		};

		let mut state = 0x9e37_79b9_7f4a_7c15_u64;
		let mut next = || {
			state ^= state << 13;
			state ^= state >> 7;
			state ^= state << 17;
			state
		};

		let mut plain = 0;
		for _ in 0..CASES {
			let seed = SEEDS[usize::try_from(next() % SEEDS.len() as u64).unwrap()];
			let mut text: Vec<char> = seed.chars().collect();
			for _ in 0..next() % 12 {
				let random = next();
				let pick = usize::try_from(random >> 8).unwrap();
				let ch = match random % 8 {
					0..=3 => char::from(FAVOURED[pick % FAVOURED.len()]),
					4..=6 => char::from(b' ' + u8::try_from(pick % 95).unwrap()),
					_ => ['\t', '\n', 'ä', 'İ', '\u{200b}', 'Ａ', '．', '\u{0}'][pick % 8],
				};
				let at = usize::try_from(random >> 32).unwrap() % (text.len() + 1);
				if random & (1 << 31) != 0 && at < text.len() {
					text[at] = ch;
				} else {
					text.insert(at, ch);
				}
			}
			plain += check(&text.into_iter().collect::<String>());
		}

		// Most of what is generated has to be plain, or this checks next to nothing.
		assert!(
			plain > CASES / 20,
			"only {plain} of {CASES} cases were plain"
		);
	}
}
