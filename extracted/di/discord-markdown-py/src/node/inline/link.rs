//! Link parsing.
//!
//! All links are URLs, but are highly restricted to prevent abuse. A link carries its URL as an
//! [`Href`], its serialization.

use std::{
	borrow::Cow,
	cell::{Cell, RefMut},
};

use derive_where::derive_where;
use icu_properties::{CodePointMapData, CodePointMapDataBorrowed, props::GeneralCategory};
use memchr::memchr_iter;
use rustc_hash::{FxHashMap, FxHashSet};
use url::{SyntaxViolation, Url};

use crate::{
	Input,
	bytes::{ByteFinder, ByteSet},
	context::Context,
	error::{Fail, PResult},
	href::{Href, PlainUrl},
	lossless::TokenKind,
	node::{Element, Elements, Sequence},
	range::delim,
	scope::Scope,
	span::{InputExt, Span, Spanned, Trace, token},
};

pub mod auto;
pub mod contact;
pub mod detection;
pub mod masked;
pub mod scheme;

/// The subdomains a Discord app domain may carry: the deployment environments, plus `www.`.
pub const APP_SUBDOMAINS: [&str; 3] = ["canary.", "ptb.", "www."];

/// There is no canary `discord.gg`, so the invite and template hosts take only `www.`.
pub const WWW_SUBDOMAIN: [&str; 1] = ["www."];

/// Leading path segments of a Discord app domain that the client routes.
///
/// Sorted for binary search.
pub const APP_PATHS: [&str; 15] = [
	"__development",
	"activities",
	"application-directory",
	"channels",
	"discovery",
	"events",
	"game-servers",
	"game-shop",
	"games",
	"invite",
	"oauth2",
	"quests",
	"shop",
	"template",
	"users",
];

/// What a [`SchemalessDomain`] accepts as a path when no scheme was written.
///
/// Without this, `discord.com/anything at all` reads as a link, which dresses arbitrary text up as
/// something the client would resolve.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PathFilter {
	/// A single invite or template code, as in `discord.gg/discord-developers`.
	Code,
	/// One of these leading segments.
	///
	/// The slice MUST be sorted.
	Segments(&'static [&'static str]),
}

impl PathFilter {
	/// Whether `path`, a URL's path as [`Url::path`] gives it, is one this filter accepts.
	#[must_use]
	fn accepts(self, path: &str) -> bool {
		// as `Url::path_segments`, which has none for a URL that cannot be a base
		let Some(segments) = path.strip_prefix('/').map(|path| path.split('/')) else {
			return false;
		};
		// A trailing slash and an empty path both yield empty segments.
		let mut segments = segments.filter(|segment| !segment.is_empty());

		match self {
			Self::Code => {
				segments.next().is_some_and(|code| {
					code.chars()
						.all(|ch| ch.is_ascii_alphanumeric() || ch == '-')
				}) && segments.next().is_none()
			}
			// A bare host is just the name of the site, not a link to anything in particular.
			Self::Segments(allowed) => segments
				.next()
				.is_some_and(|segment| allowed.binary_search(&segment).is_ok()),
		}
	}
}

/// A domain that parses without a scheme, given `https`.
///
/// These exist for `join my discord server at discord.gg/discord-developers`, where the user isn't
/// required to write a scheme. Only the paths the client resolves are worth that convenience, hence
/// the [`PathFilter`].
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct SchemalessDomain {
	/// The registrable domain, e.g. `discord.com`.
	pub domain: &'static str,
	/// Subdomains that may precede [`Self::domain`], with their trailing dots.
	pub subdomains: &'static [&'static str],
	/// The paths this domain accepts without a scheme.
	pub path: PathFilter,
}

impl SchemalessDomain {
	/// Whether `text` begins with this domain.
	///
	/// Only a gate: a prefix match also accepts `discord.company.com`, so [`Self::matches_host`]
	/// is what decides.
	#[must_use]
	fn starts(&self, text: &str) -> bool {
		if text.starts_with(self.domain) {
			return true;
		}

		self.subdomains.iter().any(|subdomain| {
			text.strip_prefix(subdomain)
				.is_some_and(|rest| rest.starts_with(self.domain))
		})
	}

	/// Whether `text` begins with this domain, give or take an allowed subdomain, with nothing
	/// after it that carries on the host.
	///
	/// Unlike [`Self::starts`], this turns away `discord.company.com` before anything parses it: an
	/// ASCII letter, digit or `-` after the domain can only make the host a different one, which
	/// [`Self::matches_host`] would reject. Anything else is left for the parse to decide.
	#[must_use]
	pub fn begins_host(&self, text: &str) -> bool {
		let text = self
			.subdomains
			.iter()
			.find_map(|subdomain| text.strip_prefix(subdomain))
			.unwrap_or(text);

		text.strip_prefix(self.domain).is_some_and(|rest| {
			!rest
				.bytes()
				.next()
				.is_some_and(|byte| byte.is_ascii_alphanumeric() || byte == b'-')
		})
	}

	/// Whether the authority of `url`, which was parsed from a link written without a scheme, is
	/// this domain and nothing else: the host, give or take an allowed subdomain, with no port or
	/// credentials to put the reader somewhere other than where the text reads.
	#[must_use]
	fn is_authority_of(&self, url: &Url) -> bool {
		url.host_str().is_some_and(|host| self.matches_host(host))
			&& url.port().is_none()
			&& url.username().is_empty()
			&& url.password().is_none()
	}

	/// The bytes that can begin this domain, with or without one of its subdomains.
	pub fn first_bytes(&self) -> impl Iterator<Item = u8> {
		std::iter::once(self.domain)
			.chain(self.subdomains.iter().copied())
			.filter_map(|start| start.bytes().next())
	}

	/// Whether `host` is this domain, give or take an allowed subdomain.
	#[must_use]
	fn matches_host(&self, host: &str) -> bool {
		if host == self.domain {
			return true;
		}

		self.subdomains
			.iter()
			.any(|subdomain| host.strip_prefix(subdomain) == Some(self.domain))
	}
}

/// The schemaless domain `text` begins with, if it begins with one.
///
/// Only a gate, as [`SchemalessDomain::starts`] is.
fn schemaless_domain(text: &str) -> Option<&'static SchemalessDomain> {
	SCHEMALESS_DOMAINS
		.iter()
		.find(|schemaless_domain| schemaless_domain.starts(text))
}

/// The domains that do not require a scheme, and the paths each accepts without one.
pub const SCHEMALESS_DOMAINS: [SchemalessDomain; 4] = [
	SchemalessDomain {
		domain: "discord.gg",
		subdomains: &WWW_SUBDOMAIN,
		path: PathFilter::Code,
	},
	SchemalessDomain {
		domain: "discord.new",
		subdomains: &WWW_SUBDOMAIN,
		path: PathFilter::Code,
	},
	SchemalessDomain {
		domain: "discord.com",
		subdomains: &APP_SUBDOMAINS,
		path: PathFilter::Segments(&APP_PATHS),
	},
	SchemalessDomain {
		domain: "discordapp.com",
		subdomains: &APP_SUBDOMAINS,
		path: PathFilter::Segments(&APP_PATHS),
	},
];

/// How a link was written.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
#[cfg_attr(
	feature = "serde",
	derive(serde::Serialize, serde::Deserialize),
	serde(rename_all = "snake_case")
)]
pub enum LinkKind {
	/// A bare URL.
	Detected,
	/// `<url>`.
	Auto,
	/// `<+phone>` or `<email>`.
	Contact,
	/// `[text](url)`, optionally with a title.
	Masked,
}

/// A link to a URL.
#[derive_where(Debug, Clone, PartialEq, Eq; N)]
#[cfg_attr(
	feature = "serde",
	derive(serde::Serialize, serde::Deserialize),
	serde(bound(
		serialize = "N: serde::Serialize",
		deserialize = "N: serde::Deserialize<'de>"
	))
)]
pub struct Link<S: Span, N> {
	/// How the link was written.
	pub kind: LinkKind,
	/// Whether the URL was wrapped in `<>`, as in `<url>`, `<email>`, `<+phone>` or
	/// `[text](<url>)`. Discord does not unfurl or embed a link written this way.
	pub bracketed: bool,
	/// The text of the link. Never contains emoji or link elements.
	pub text: Option<Sequence<S, N>>,
	pub url: Href,
	pub title: Option<String>,
}

/// A parsed link, with the syntax it was written with outside its text.
pub type ParsedLink<'data, S> = (Link<S, Element<'data, S>>, <S as Span>::Syntax);

/// Whether a character can belong to a link.
// ^((?:https?|steam):\/\/[^\s<]+[^<.,:;"'\]\s])
fn is_link_char(ch: char) -> bool {
	!ch.is_ascii_whitespace() && ch != '<'
}

/// Whether a character is punctuation that a link can contain but not end with. That includes
/// modifier delimiters, so `**https://discord.com**` is a bold link, while `foo_bar` and
/// `Endemic_(epidemiology)` stay inside one.
const fn is_trailing_punctuation(ch: char) -> bool {
	matches!(
		ch,
		'.' | ',' | ':' | ';' | '"' | '\'' | ']' | '*' | '_' | '~' | '|'
	)
}

/// Whether a character terminates a link.
fn is_terminal_char(ch: char) -> bool {
	is_trailing_punctuation(ch) || matches!(ch, '<' | ')') || ch.is_ascii_whitespace()
}

/// Whether `byte` is a link character that [`link_chars_run`] takes without a second look: printable
/// ASCII that cannot end a link, open or close a group, or begin the terminal of any scope.
const fn is_plain_link_byte(byte: u8) -> bool {
	byte.is_ascii_graphic()
		&& !is_trailing_punctuation(byte as char)
		&& !matches!(byte, b'<' | b'>' | b'(' | b')' | b'[')
}

/// Every byte but those of [`is_plain_link_byte`]: where a run of them ends.
static NOT_PLAIN_LINK_BYTES: ByteFinder = {
	let mut bytes = ByteSet::new();
	let mut byte = u8::MIN;
	loop {
		if !is_plain_link_byte(byte) {
			bytes.insert(byte);
		}
		if byte == u8::MAX {
			break;
		}
		byte += 1;
	}
	ByteFinder::new(bytes)
};

/// Consume a link character that is not terminal. A balanced `(…)` group is consumed whole by
/// [`link_chars_run`], so any `)` reaching here is unmatched and belongs to the surrounding text
/// unless the link plainly runs past it: `https://discord.com).` ends at `com`.
fn non_terminal_link_chars(input: &mut Input) -> PResult<()> {
	if let Some(after) = input.strip_prefix(')')
		&& after.chars().next().is_some_and(|ch| !is_terminal_char(ch))
	{
		input.advance(1);
		return Ok(());
	}

	// A run of punctuation only belongs to the link if the link carries on past it:
	// `https://discord.com.).` ends at `com`, while `https://discord.com.)x` does not.
	let punctuation = input.take_while(is_trailing_punctuation).len();
	if punctuation > 0 {
		return if input.matches(non_terminal_link_chars)? {
			Ok(())
		} else {
			Err(Fail::NoMatch)
		};
	}

	non_terminal_char(input)
}

/// Like [`non_terminal_link_chars`] but never consumes `)`. Used inside balanced parentheses,
/// where the enclosing group must find its closing paren on the first try to avoid O(n²)
/// backtracking on URLs with many nested groups (e.g. `key=(value:(nested))`).
///
/// A run of punctuation is consumed whole, and only when a link character follows it, so the
/// link can carry on through `foo..bar` without picking up the `..` in `foo..`. Inside a group
/// that following character can be the group's closing `)`, which keeps `(foo.)` together.
fn non_terminal_link_chars_no_close_paren(input: &mut Input) -> PResult<()> {
	let punctuation = input.take_while(is_trailing_punctuation).len();
	if punctuation > 0 {
		return if input.peek().is_some_and(is_link_char) {
			Ok(())
		} else {
			Err(Fail::NoMatch)
		};
	}

	non_terminal_char(input)
}

/// Whether `input` begins with a run of punctuation that ends in the `](` between a masked link's
/// text and its destination.
///
/// A link written without delimiters ends there. Otherwise a masked link that is not one, like
/// `[https://example.com/](foobar)`, leaves its text to be read as a link to
/// `https://example.com/](foobar)`, masked link syntax and all.
fn opens_destination(input: &Input) -> bool {
	// every trailing punctuation character is ASCII
	let bytes = input.as_bytes();
	let punctuation = bytes
		.iter()
		.take_while(|&&byte| is_trailing_punctuation(char::from(byte)))
		.count();
	punctuation > 0
		&& bytes[punctuation - 1] == masked::TEXT_TERMINAL
		&& bytes.get(punctuation) == Some(&masked::LINK_OPENER)
}

/// Consume a single character that cannot terminate a link.
fn non_terminal_char(input: &mut Input) -> PResult<()> {
	input.satisfy(|ch| !is_terminal_char(ch)).map(|_| ())
}

/// Consume a run of link characters, at least one, with any balanced `(…)` groups in it.
///
/// Groups nest without recursion: `opens` holds the offset of each `(` still waiting for its `)`.
/// A group whose content stops anywhere but a `)` is unclosed, and so is every group around it,
/// since each would carry on from that `(` exactly as its content did. They all go into
/// `unclosed`, never to be tried again, and the run resumes at the outermost of them as an
/// ordinary character. Retrying them instead makes `https://a.b/((((…x` re-scan every level
/// inside each one, which is exponential in the nesting.
///
/// The run stops early once it reaches `reach` outside every group. Nothing it has consumed there
/// can be given back, since a group only ever rewinds to its own `(`, so the whole run would end
/// at or past that point: a run that stops short of `reach` is the whole run, and one that does
/// not reads only as far as it has to.
///
/// A masked link's destination is read from and written to `ends`, the run ends its inline loop
/// has found so far. See [`link_chars_run`].
fn scan_link_chars(
	input: &mut Input,
	context: &Context,
	reach: usize,
	mut ends: Option<&mut FxHashMap<usize, usize>>,
) -> PResult<()> {
	// Inside balanced parens, use the stricter variant so ) is never consumed as a link char.
	// This ensures the group's closing `)` always matches without backtracking. A masked link's
	// URL is closed by `)` the same way, so punctuation right before it stays in the URL rather
	// than leaving the masked link without its closing paren.
	let outer_non_terminal = if context.scope == Scope::MaskedLinkLink {
		non_terminal_link_chars_no_close_paren
	} else {
		non_terminal_link_chars
	};
	// Delimiters say where these URLs end, so `](` inside one is just part of the URL.
	let delimited = matches!(context.scope, Scope::AutoLink | Scope::MaskedLinkLink);

	let start = input.start;
	// Only a `(` in the masked-link divider can start a later destination.
	let bytes = input.content.as_bytes();
	let is_destination =
		|open: usize| open > start && bytes[open - start - 1] == masked::TEXT_TERMINAL;
	let mut suffixes = Vec::new();
	let mut opens = Vec::new();
	let mut outermost = *input;
	let mut unclosed = FxHashSet::default();
	loop {
		if opens.is_empty() && input.start >= reach {
			break;
		}

		let plain = NOT_PLAIN_LINK_BYTES.find_in(input.as_bytes());
		if plain > 0 {
			input.advance(plain);
			continue;
		}

		let at_open = input.peek() == Some('(');
		// A destination starting just inside this `(` may have been scanned already, on its
		// own or inside another run. Where it ended says how this group does, unread: `[` is
		// tried before the `[` it holds, so a masked link's destination can as easily contain
		// the ones tried before it as the ones tried after.
		let known_end = ends
			.as_deref()
			.filter(|_| at_open && is_destination(input.start))
			.and_then(|ends| ends.get(&(input.start + 1)).copied());
		if let Some(end) = known_end {
			if bytes.get(end - start) == Some(&masked::LINK_TERMINAL) {
				input.advance(end + 1 - input.start);
				continue;
			}
			unclosed.insert(input.start);
		}
		if at_open && !unclosed.contains(&input.start) {
			if opens.is_empty() {
				outermost = *input;
			}
			opens.push(input.start);
			input.advance(1);
			continue;
		}

		if input
			.attempt(|input| unmatched_delim(input, context))?
			.is_some()
		{
			continue;
		}

		let inside_parens = !opens.is_empty();
		let non_terminal = if inside_parens {
			non_terminal_link_chars_no_close_paren
		} else {
			outer_non_terminal
		};
		// an unclosed `(` ends the group it is in
		let ends_here = (inside_parens && at_open)
			|| (!delimited && opens_destination(input))
			|| context.at_terminal(input)
			|| input.attempt(non_terminal)?.is_none();
		if !ends_here {
			if at_open && ends.is_some() && is_destination(input.start - 1) {
				// The outer scan consumed an unclosed opener as ordinary text.
				// A destination starting just after it sees the same remaining run.
				suffixes.push(input.start);
				if let Some(end) = known_end {
					// That run is already known, and this one ends where it did.
					input.advance(end - input.start);
					break;
				}
			}
			continue;
		}

		if !inside_parens {
			break;
		}
		// an empty pair -- `prepareForReuse()` -- closes too
		if input.eat(")") {
			let open = opens.pop().expect("inside a group");
			if let Some(ends) = ends.as_deref_mut()
				&& is_destination(open)
			{
				ends.insert(open + 1, input.start - 1);
			}
		} else {
			unclosed.extend(opens.drain(..));
			*input = outermost;
		}
	}

	if let Some(ends) = ends {
		ends.extend(suffixes.into_iter().map(|offset| (offset, input.start)));
	}
	Ok(())
}

/// What one inline loop has learned about the destinations of the masked links in its input.
///
/// Destinations nest, since every `](` inside one opens another, so the masked links a loop tries
/// read the same text again and again. Everything here is keyed by offset, so it holds for one
/// input and one enclosing grammar: [`crate::node::inline::inline`] starts each loop with its own,
/// in [`Context::masked_destinations`].
///
/// What it holds is for the parsers of this module alone, which are the ones that keep it. To
/// anything else it is only something to start empty, with [`Default`], and hand on.
#[derive(Debug, Default)]
pub struct MaskedDestinations {
	/// Where the run of link characters that starts at an offset ends, for the offsets just inside
	/// a `](`. Kept by the scan itself, in [`link_chars_run`].
	run_ends: FxHashMap<usize, usize>,
	/// Whether a link closes at an offset where its destination's run ended: with a `)`, or with
	/// a title and then one. Every destination left unclosed inside a run ends where that run
	/// does, so they all ask this of the same offset. Kept by the destination parser in [`masked`].
	closes: FxHashMap<usize, bool>,
}

/// Consume a run of link characters, at least one, with any balanced `(…)` groups in it; see
/// [`scan_link_chars`].
///
/// The destinations of masked links share what their scans find. Every `](` in a destination
/// begins another, and they overlap either way round: `[a](x:[b](y:` tries the outer one first,
/// which reads the inner one on its way, and `[[b](y:](x:` tries the inner one first, which the
/// outer one then holds. Read independently, a run of either is quadratic.
///
/// Inside a group and at the outer level a destination's scan uses the same punctuation rule and
/// stops at a bare `)`, so the run that starts just inside a `(` is exactly what that group
/// holds: it ends at the `)` that closes the group, or short of one if nothing does. That makes
/// one run's end good for every scan that meets it, whichever came first.
fn link_chars_run(input: &mut Input, context: &Context, reach: usize) -> PResult<()> {
	let start = input.start;
	// Only full masked destination scans share these endpoints.
	let mut ends = context
		.masked_destinations
		.as_ref()
		.filter(|_| context.scope == Scope::MaskedLinkLink && reach == usize::MAX)
		.map(|destinations| {
			RefMut::map(destinations.borrow_mut(), |destinations| {
				&mut destinations.run_ends
			})
		});

	if let Some(&end) = ends.as_deref().and_then(|ends| ends.get(&start)) {
		input.advance(end - start);
	} else {
		scan_link_chars(input, context, reach, ends.as_deref_mut())?;
		if let Some(ends) = ends.as_deref_mut() {
			// a later run that holds this one need not read it again
			ends.insert(start, input.start);
		}
	}

	if input.start == start {
		Err(Fail::NoMatch)
	} else {
		Ok(())
	}
}

/// Consume a delimiter run that an earlier round left out of a URL and then found to match
/// nothing. Trailing punctuation only stays out of a URL in case it closes a modifier, as in
/// `_https://example.com_`, so a run that closes nothing is the URL's after all: a path can end
/// in `_`.
fn unmatched_delim(input: &mut Input, context: &Context) -> PResult<()> {
	let delim = delim::delim(input, context.syntaxes)?;
	if context.matched_nothing(delim.start) {
		Ok(())
	} else {
		Err(Fail::NoMatch)
	}
}

/// Parse content that is considered part of the link.
///
/// Each scan costs a unit of fuel, whether or not what it reads turns out to be a URL: a run can
/// hold a candidate at every scheme in it, and each one can read to the end of the run. The scan
/// itself is linear in what it reads; see [`link_chars_run`].
#[tracing::instrument(
	name = "link_chars_parser",
	level = "trace",
	skip_all,
	fields(ok, output)
)]
fn link_chars<'data>(input: &mut Input<'data>, context: &Context) -> PResult<&'data str> {
	context.remaining_fuel().spend()?;
	input
		.recognize(|input| link_chars_run(input, context, usize::MAX))
		.trace()
}

/// Parse a URL and verify that it has valid schemes. This is _not_ the same as
/// [`detection::starts_at`] which is more restrictive and includes non-schemes.
///
/// # Errors
/// If the content does not begin with a valid URL.
pub fn verify_url(input: &mut Input, context: &Context) -> PResult<Href> {
	let text = link_chars(input, context)?;
	parse_and_validate_url(text, context.dev_links).ok_or(Fail::NoMatch)
}

/// Parse a URL that is shown as it is written, as a detected link's or an auto link's is, with the
/// text to show for it if the URL alone would not read back as written.
///
/// That is a URL written without a scheme: the reader wrote `discord.gg/abc`, not
/// `https://discord.gg/abc`. Its text is a [`TokenKind::Text`] token in place of the
/// [`TokenKind::Url`] one, as a contact link's is.
///
/// # Errors
/// If the content does not begin with a valid URL.
pub fn shown_url<'data, S: Span>(
	input: &mut Input<'data>,
	context: &Context,
) -> PResult<(Href, Option<Elements<'data, S>>, S::Syntax)> {
	let start = input.start;
	let text = link_chars(input, context)?;
	let url = parse_and_validate_url(text, context.dev_links).ok_or(Fail::NoMatch)?;
	if schemaless_domain(text).is_none() {
		return Ok((url, None, token::<S>(TokenKind::Url, start, input.start)));
	}

	// the text records its token; the sequence holding it spans the same, bare
	let mut span: S = input.span(start);
	span.attach(token::<S>(TokenKind::Text, start, input.start));
	let text = Spanned {
		value: vec![Spanned {
			value: Element::Text(text.into()),
			span,
		}],
		span: input.span(start),
	};
	Ok((url, Some(text), S::Syntax::default()))
}

/// Whether `text` begins as something [`parse_and_validate_url`] accepts has to: with one of
/// [`SCHEMALESS_DOMAINS`], or with the name of one of [`scheme::ALL`] that `dev_links` permits and
/// its `:`, once the spaces and controls the URL parser drops from the start are past. Text that
/// carries on from there may still not be a URL, but text that does not begin so never is, however
/// it carries on.
///
/// That is all it takes to turn away what a `<` begins nearly everywhere it is not an auto link,
/// like a mention, without reading on to where it ends.
#[must_use]
pub fn may_begin_url(text: &str, dev_links: bool) -> bool {
	let bytes = text.as_bytes();
	// a domain and a scheme both begin with a letter, which is as far as most text gets
	if !bytes
		.first()
		.is_some_and(|&byte| byte <= b' ' || byte.is_ascii_alphabetic())
	{
		return false;
	}
	if schemaless_domain(text).is_some() {
		return true;
	}
	// The parser also drops every tab and line ending inside the scheme, but as a syntax
	// violation, so a scheme only counts written whole.
	let bytes = &bytes[bytes.iter().take_while(|&&byte| byte <= b' ').count()..];
	scheme::ALL.iter().any(|scheme| {
		let name = scheme.name().as_bytes();
		scheme.allowed_by(dev_links)
			&& bytes.get(name.len()) == Some(&b':')
			&& bytes[..name.len()].eq_ignore_ascii_case(name)
	})
}

/// Parse text content as a URL, ensuring that the URL is safe.
///
/// Returns [`None`] if the URL is invalid, either because it is not a URL or because it fails
/// validation.
///
/// Adds a schema to any [`SCHEMALESS_DOMAINS`] before parsing, although an allowed schemaless
/// domain can still fail parsing for other reasons -- including its [`PathFilter`], which only a
/// link written without a scheme has to satisfy. `https://discord.com/developers/docs` is an
/// ordinary URL; `discord.com/developers/docs` is not a link at all.
///
/// The resulting scheme is one of [`scheme::ALL`] that `dev_links` permits. If it is [`scheme::DEV`],
/// the [`Url::domain`] is one of [`scheme::VALID_DEV_DOMAINS`].
///
/// Nearly every link is a [`PlainUrl`], which is read without the URL parser; see
/// `plain_validates`. Only the rest are parsed.
///
/// # Panics
/// If a new [`SyntaxViolation`] has been added upstream without updating the internal logic.
#[must_use]
pub fn parse_and_validate_url(text: &str, dev_links: bool) -> Option<Href> {
	if text.is_empty() {
		return None;
	}

	let schemaless = schemaless_domain(text);
	let plain = match schemaless {
		Some(_) => PlainUrl::https_implied(text),
		None => PlainUrl::parse(text),
	};
	if let Some(plain) = plain {
		return plain_validates(&plain, text, schemaless, dev_links).then(|| plain.href());
	}

	parsed_url_validates(text, schemaless, dev_links).map(Href::from)
}

/// Whether `plain`, read from `text`, passes [`parse_and_validate_url`]: whether the URL the parser
/// reads `text` as would pass [`parsed_url_validates`].
///
/// A [`PlainUrl`] is printable ASCII, so it has no suspicious whitespace, and it begins with a
/// letter. The parser reads it without a syntax violation, and with no port or credentials, and
/// reads its host and path as `plain` does. What is left to check is the rest.
fn plain_validates(
	plain: &PlainUrl,
	text: &str,
	schemaless: Option<&SchemalessDomain>,
	dev_links: bool,
) -> bool {
	// As `has_percent_encoded_domain` reads it, the host runs to the first `/`, so a query or
	// fragment straight after the host is taken as part of it. A plain host holds no `%` itself.
	let after_scheme = match schemaless {
		Some(_) => text,
		None => &text[plain.scheme().len() + "://".len()..],
	};
	let host_end = after_scheme.find('/').unwrap_or(after_scheme.len());
	if contains_percent_encoding(&after_scheme[..host_end]) {
		return false;
	}

	if let Some(schemaless_domain) = schemaless
		&& !(schemaless_domain.matches_host(plain.host())
			&& schemaless_domain.path.accepts(plain.path()))
	{
		return false;
	}

	// `http` and `https` are each a `scheme::Standard`, whose only requirement is a host
	scheme::ALL
		.iter()
		.any(|scheme| scheme.allowed_by(dev_links) && scheme.name() == plain.scheme())
}

/// [`parse_and_validate_url`], by parsing `text`, which [`schemaless_domain`] gives `schemaless`.
fn parsed_url_validates(
	text: &str,
	schemaless: Option<&SchemalessDomain>,
	dev_links: bool,
) -> Option<Url> {
	// if the text contains any suspicious whitespace, this URL is suspicious
	if has_suspicious_whitespace(text) {
		return None;
	}
	// A URL begins with its scheme, and a scheme with a letter, once the parser has dropped the
	// spaces and controls before it. Much of what is tried as a URL is plainly not one, like the
	// inside of a mention, and this saves parsing it to find that out.
	if !text
		.bytes()
		.find(|&byte| byte > b' ')
		.is_some_and(|byte| byte.is_ascii_alphabetic())
	{
		return None;
	}

	let text = match schemaless {
		Some(_) => Cow::Owned(format!("https://{text}")),
		None => Cow::Borrowed(text),
	};

	let has_syntax_violation = Cell::new(false);
	Url::options()
		.syntax_violation_callback(Some(&|violation| {
			match violation {
    			// less than 2 slashes separating the scheme and host
    			// e.g. https:/discord.com -> https://discord.com
				SyntaxViolation::ExpectedDoubleSlash
				// has at least one backslash somewhere in the URL where a forward slash should normally be
				// https://discord.com\app -> https://discord.com/app
				| SyntaxViolation::Backslash
				// tab and new line are not normally part of URLs
				// https://\tdiscord.com -> https://discord.com
				| SyntaxViolation::TabOrNewlineIgnored => {
					has_syntax_violation.set(true);
				}
				// this can change the visual representation (since they will get encoded)
				SyntaxViolation::NonUrlCodePoint
				// we don't allow file scheme at all
				| SyntaxViolation::ExpectedFileDoubleSlash
				| SyntaxViolation::FileWithHostAndWindowsDrive
				// fragments aren't super important for validation
				| SyntaxViolation::NullInFragment
				// this only happens in the path segment, which doesn't get decoded
				| SyntaxViolation::PercentDecode
				// the parser doesn't capture content that begins or ends with whitespace
				| SyntaxViolation::C0SpaceIgnored
				// while this is not recommended, who are we to stop them?
				| SyntaxViolation::EmbeddedCredentials
				| SyntaxViolation::UnencodedAtSign => {}
				_ => panic!("unexpected syntax violation: {violation}")
			}
		}))
		.parse(&text)
		.ok()
		.filter(|url| {
			// All URLs must pass these conditions
			if has_syntax_violation.get() || has_percent_encoded_domain(url.scheme(), &text) {
				return false;
			}

			// A URL that only got its scheme because it looked schemaless has to earn it. The host
			// comes from the parsed URL rather than the prefix that matched above, because a prefix
			// is not a host: `discord.company.com` starts with `discord.com`.
			if let Some(schemaless_domain) = schemaless
				&& !(schemaless_domain.is_authority_of(url)
					&& schemaless_domain.path.accepts(url.path()))
			{
				return false;
			}

			scheme::ALL
				.iter()
				.any(|scheme| scheme.allowed_by(dev_links) && scheme.validate(url))
		})
}

/// Whether any URL whose authority ends where `text` does could pass [`parse_and_validate_url`].
///
/// `text` is a link's text cut off at the character that ends its authority: the first `/`, `?`
/// or `#` after the scheme's slashes, or a `\` too for a scheme the URL standard calls special. The
/// URL parser reads the scheme, credentials, host and port off that prefix alone, and nothing after
/// it can make the parse fail, so a prefix that does not parse, or whose authority validation
/// turns down, rules out every URL it begins. That is what lets link detection reject a candidate
/// without reading to the end of its run. What depends on the rest -- syntax violations, the path
/// a schemaless domain accepts -- is left to [`parse_and_validate_url`], so `true` decides nothing.
///
/// Every scheme a candidate can carry is validated by its scheme and authority alone; a
/// [`scheme::Contact`] reads the path, but never begins a candidate.
#[must_use]
fn authority_could_validate(text: &str, dev_links: bool) -> bool {
	plainly_validates(text) || parsed_authority_could_validate(text, dev_links)
}

/// [`authority_could_validate`], by parsing `text`.
fn parsed_authority_could_validate(text: &str, dev_links: bool) -> bool {
	if has_suspicious_whitespace(text) {
		return false;
	}

	// The character after `text` ends the authority, and no domain contains one, so a domain that
	// begins the whole URL begins `text`.
	let schemaless = schemaless_domain(text);
	let text = match schemaless {
		Some(_) => Cow::Owned(format!("https://{text}")),
		None => Cow::Borrowed(text),
	};

	let Ok(url) = Url::parse(&text) else {
		return false;
	};
	// the host this reads runs to the first `/`, so the whole URL's runs at least as far
	if has_percent_encoded_domain(url.scheme(), &text) {
		return false;
	}
	if let Some(schemaless_domain) = schemaless
		&& !schemaless_domain.is_authority_of(&url)
	{
		return false;
	}

	scheme::ALL
		.iter()
		.any(|scheme| scheme.allowed_by(dev_links) && scheme.validate(&url))
}

/// Whether `text` is an authority that [`authority_could_validate`] accepts without having to
/// parse it: `http://` or `https://` and a host, or a schemaless domain alone, where the host is
/// plainly a domain name.
///
/// Nearly every link is written this way, and its authority would otherwise be parsed twice, here
/// and then with the rest of the URL. This only ever saves the first of those: anything it is not
/// sure of is left to the parser.
fn plainly_validates(text: &str) -> bool {
	match schemaless_domain(text) {
		Some(domain) => domain.matches_host(text),
		None => [scheme::HTTPS, scheme::HTTP].iter().any(|scheme| {
			text.strip_prefix(scheme::Scheme::name(scheme))
				.and_then(|rest| rest.strip_prefix("://"))
				.is_some_and(is_plain_domain)
		}),
	}
}

/// Whether `host` is a domain name that the URL parser takes as it is written: labels of lowercase
/// letters, digits and hyphens, none of them empty, with nothing for the parser to decode or to
/// read as a number.
///
/// The parser reads a host whose last label is a number as an IPv4 address, which can fail, and
/// decodes a label that begins `xn--` as Punycode, which can too.
fn is_plain_domain(host: &str) -> bool {
	let mut labels = host.split('.');
	let begins_with_a_letter =
		|label: &str| label.as_bytes().first().is_some_and(u8::is_ascii_lowercase);

	labels.next_back().is_some_and(begins_with_a_letter)
		&& host.split('.').all(|label| {
			!label.is_empty()
				&& !label.starts_with("xn--")
				&& label
					.bytes()
					.all(|byte| byte.is_ascii_lowercase() || byte.is_ascii_digit() || byte == b'-')
		})
}

/// Whether `scheme` is one the URL standard calls special, which ends an authority at `\` as well
/// as `/` and takes any run of either after its `:`.
#[must_use]
fn is_special_scheme(scheme: &str) -> bool {
	matches!(scheme, "ftp" | "file" | "http" | "https" | "ws" | "wss")
}

/// Manually parse the host section of the URL from `url_str` and return whether it has any
/// percent-encoded characters in it. This is a best-effort attempt and is not URL-compliant.
fn has_percent_encoded_domain(scheme: &str, url_str: &str) -> bool {
	// nearly every URL begins with its scheme, where the search below would find it first anyway
	if let Some(after_scheme) = url_str
		.strip_prefix(scheme)
		.and_then(|rest| rest.strip_prefix("://"))
	{
		let host_end = after_scheme.find('/').unwrap_or(after_scheme.len());
		return contains_percent_encoding(&after_scheme[..host_end]);
	}

	// we can assume 2 slashes are present because we validate this assumption before calling this function
	let scheme_and_separator = format!("{scheme}://");

	if let Some(host_start) = url_str.find(&scheme_and_separator) {
		let after_scheme = &url_str[host_start + scheme_and_separator.len()..];

		let host_end = after_scheme.find('/').unwrap_or(after_scheme.len());

		let raw_host = &after_scheme[..host_end];
		contains_percent_encoding(raw_host)
	} else {
		false
	}
}

/// Check whether the string contains any percent-encoded characters.
fn contains_percent_encoding(s: &str) -> bool {
	let bytes = s.as_bytes();
	memchr_iter(b'%', bytes).any(|percent| {
		matches!(
			bytes.get(percent + 1..percent + 3),
			Some([first, second]) if first.is_ascii_hexdigit() && second.is_ascii_hexdigit()
		)
	})
}

/// Every byte of a character that might be [`is_suspicious_whitespace`]: the ASCII that is, which
/// is every control but `\n`, and anything outside ASCII.
static MAYBE_SUSPICIOUS_WHITESPACE: ByteFinder = {
	let mut bytes = ByteSet::new();
	let mut byte = u8::MIN;
	loop {
		if !byte.is_ascii() || (byte.is_ascii_control() && byte != b'\n') {
			bytes.insert(byte);
		}
		if byte == u8::MAX {
			break;
		}
		byte += 1;
	}
	ByteFinder::new(bytes)
};

/// Whether any character of `text` is [`is_suspicious_whitespace`].
fn has_suspicious_whitespace(text: &str) -> bool {
	// Everything before the first byte that might be is ASCII that is not, so that byte begins
	// a character, and only the characters from there on need a closer look.
	let first = MAYBE_SUSPICIOUS_WHITESPACE.find_in(text.as_bytes());
	text[first..].chars().any(is_suspicious_whitespace)
}

/// Check whether a character is considered suspicious whitespace. Suspicious whitespace includes
/// the following Unicode categories, excluding \n and space:
///
/// - [`GeneralCategory::Format`]
/// - [`GeneralCategory::LineSeparator`]
/// - [`GeneralCategory::Control`]
/// - [`GeneralCategory::SpaceSeparator`]
///
/// Some other characters not normally included in these sets are manually included.
fn is_suspicious_whitespace(ch: char) -> bool {
	static CODE_POINTS: CodePointMapDataBorrowed<'static, GeneralCategory> =
		CodePointMapData::new();

	if matches!(ch, '\n' | ' ') {
		return false;
	}
	// the only suspicious ASCII is the controls, which skips the lookup for nearly every character
	if ch.is_ascii() {
		return ch.is_ascii_control();
	}

	matches!(
		ch,
		'\u{034f}' | // combining grapheme joiner
		'\u{17b4}' | // khmer vowel inherent aq
		'\u{17b5}' | // khmer vowel inherent aa
		'\u{1160}' | // hangul filler {jungseong}
		'\u{3164}' | // hangul filler {chauem}
		'\u{ffa0}' // halfwidth hangurl filler
	) || matches!(
		CODE_POINTS.get(ch),
		GeneralCategory::Format
			| GeneralCategory::LineSeparator
			| GeneralCategory::ParagraphSeparator
			| GeneralCategory::Control
			| GeneralCategory::SpaceSeparator
	)
}

/// Parse a URL.
///
/// # Errors
/// If the content does not begin with a URL.
pub fn link<'data, S: Span>(
	input: &mut Input<'data>,
	context: &Context,
) -> PResult<ParsedLink<'data, S>> {
	match input.attempt(|input| masked::masked(input, context))? {
		Some(masked::Masked::Link(link)) => return Ok(link),
		// none of a spoof is a link, and every other alternative would find one in it
		Some(masked::Masked::Spoof(..)) => return Err(Fail::NoMatch),
		None => {}
	}
	if let Some(link) = input.attempt(|input| detection::detection(input, context))? {
		return Ok(link);
	}
	if let Some(link) = input.attempt(|input| auto::link(input, context))? {
		return Ok(link);
	}
	contact::contact(input, context)
}

#[cfg(test)]
mod test {
	use url::Url;

	use super::parse_and_validate_url;
	use crate::href::Href;

	/// Validate `s` with every rule allowed.
	fn validate(s: &str) -> Option<Href> {
		parse_and_validate_url(s, true)
	}

	/// Whatever validates begins the way [`super::may_begin_url`] asks, so turning text away by
	/// how it begins never loses a link: every start a URL could have, before every way it could
	/// carry on, with and without dev links.
	#[test]
	fn whatever_validates_begins_as_a_url_may() {
		use super::may_begin_url;

		const STARTS: [&str; 24] = [
			"",
			"\u{1}",
			" ",
			"\u{1f} \u{0}",
			"\t",
			"\u{a0}",
			"x",
			"@",
			"h",
			"ht\ttp",
			"HTTPS",
			"hTtP",
			"http",
			"https",
			"discord",
			"dev",
			"DEV",
			"tel",
			"sms",
			"mailto",
			"ftp",
			"a",
			"t",
			"id",
		];
		const RESTS: [&str; 22] = [
			"",
			":",
			"://",
			"://example.com",
			"://example.com/a?b#c",
			"://branch/main",
			":/example.com",
			":123",
			":a@b.co",
			":home",
			":name:123",
			"s://example.com",
			".gg/abc",
			".com/invite/abc",
			"app.com/invite/abc",
			"discord.gg/abc",
			"www.discord.gg/abc",
			"canary.discord.com/channels/1/2",
			"discord.new/abc",
			" https://example.com",
			"\u{1}https://example.com",
			"x",
		];

		let mut accepted = 0;
		for start in STARTS {
			for rest in RESTS {
				let s = format!("{start}{rest}");
				for dev_links in [true, false] {
					if parse_and_validate_url(&s, dev_links).is_some() {
						accepted += 1;
						assert!(may_begin_url(&s, dev_links), "{s:?} with {dev_links}");
					}
				}
			}
		}
		assert!(accepted > 40, "only {accepted} validated");
		// what the URL parser drops from the start does not turn the text away
		assert!(may_begin_url("\u{1} https://example.com", true));
		assert!(!may_begin_url("@123", true));
		assert!(!may_begin_url("a:name:123", true));
		assert!(!may_begin_url("dev://branch/main", false));
	}

	/// An authority accepted without parsing it is one that parsing it accepts, so that skipping
	/// the parse never keeps a candidate the parse would have turned away early.
	#[test]
	fn plain_authorities_are_ones_the_parser_accepts() {
		use super::{
			SCHEMALESS_DOMAINS, authority_could_validate, parsed_authority_could_validate,
			plainly_validates,
		};

		const LABELS: [&str; 22] = [
			"a",
			"b9",
			"example",
			"com",
			"gg",
			"discord",
			"discordapp",
			"www",
			"canary",
			"ptb",
			"x-y",
			"-x",
			"x-",
			"--",
			"9",
			"999",
			"0x1f",
			"0x",
			"9a",
			"xn--a",
			"xn--",
			"",
		];
		const PREFIXES: [&str; 6] = ["https://", "http://", "dev://", "discord://", "ftp://", ""];

		let mut hosts = Vec::new();
		for first in LABELS {
			hosts.push(first.to_owned());
			for second in LABELS {
				hosts.push(format!("{first}.{second}"));
				for third in LABELS {
					hosts.push(format!("{first}.{second}.{third}"));
				}
			}
		}

		let mut plain = 0;
		for host in &hosts {
			for prefix in PREFIXES {
				let text = format!("{prefix}{host}");
				for dev_links in [false, true] {
					if plainly_validates(&text) {
						plain += 1;
						assert!(parsed_authority_could_validate(&text, dev_links), "{text}");
					}
					assert_eq!(
						authority_could_validate(&text, dev_links),
						parsed_authority_could_validate(&text, dev_links),
						"{text}"
					);
				}
			}
		}
		assert!(plain > 1_000, "only {plain} authorities were plain");

		// what nearly every link is written with
		for text in ["https://example.com", "http://a.b9", "https://x-y.gg"] {
			assert!(plainly_validates(text), "{text}");
		}
		for domain in SCHEMALESS_DOMAINS {
			assert!(plainly_validates(domain.domain), "{}", domain.domain);
			for subdomain in domain.subdomains {
				let text = format!("{subdomain}{}", domain.domain);
				assert!(plainly_validates(&text), "{text}");
			}
		}
		// and what is left to the parser
		for text in [
			"https://",
			"https://1.2.3.4",
			"https://a.0x1f",
			"https://xn--a.com",
			"https://a..b",
			"https://a.b.",
			"https://A.b",
			"https://a:1",
			"https://a@b",
			"dev://branch",
			"discord.gg.a",
			"example.com",
		] {
			assert!(!plainly_validates(text), "{text}");
		}
	}

	/// Nothing that begins without a letter is a URL, which is what lets validation turn it away
	/// unparsed.
	#[test]
	fn only_a_letter_begins_a_url() {
		for first in (0..0x80u8)
			.map(char::from)
			.chain(['é', '\u{a0}', '\u{1f44d}'])
		{
			for rest in ["https://a.b/c", ":a", "://a.b", "a.b/c", "@a.b", ""] {
				for padding in ["", " ", "\n", " \n "] {
					let text = format!("{padding}{first}{rest}");
					if !first.is_ascii_alphabetic() && first > ' ' {
						assert!(Url::parse(&text).is_err(), "{text:?}");
						assert_eq!(validate(&text), None, "{text:?}");
					}
				}
			}
		}
		// the parser drops spaces and line endings before a scheme, so validation looks past them
		for text in [" https://a.b/c", "\nhttps://a.b/c", "  \n https://a.b/c"] {
			assert!(validate(text).is_some(), "{text:?}");
		}
	}

	/// Suspicious whitespace is found wherever it is in the text: among ASCII, and after
	/// characters outside it.
	#[test]
	fn finds_suspicious_whitespace_anywhere() {
		use super::{
			MAYBE_SUSPICIOUS_WHITESPACE, has_suspicious_whitespace, is_suspicious_whitespace,
		};

		for byte in 0..=u8::MAX {
			assert_eq!(
				MAYBE_SUSPICIOUS_WHITESPACE.set().contains(byte),
				!byte.is_ascii() || is_suspicious_whitespace(char::from(byte)),
				"{byte:#x}"
			);
		}

		for ch in [
			'\0', '\t', '\r', '\u{1b}', '\u{7f}', '\u{a0}', '\u{200b}', '\u{202e}', '\u{3164}',
		] {
			assert!(is_suspicious_whitespace(ch), "{ch:?}");
			for prefix in [
				"",
				"abc",
				"é",
				"abcdefghijklmnopqrstuvwxyz0123456789",
				"日本語 text",
			] {
				for suffix in ["", "x", "é", "abcdefghijklmnopqrstuvwxyz"] {
					let text = format!("{prefix}{ch}{suffix}");
					assert!(has_suspicious_whitespace(&text), "{text:?}");
				}
			}
		}
		for text in [
			"",
			"a b\nc",
			"https://example.com/a?b=c#d",
			"é",
			"日本語 text, and more of it than fits in a chunk",
		] {
			assert!(!has_suspicious_whitespace(text), "{text:?}");
		}
	}

	/// A percent-encoded character is a `%` and two hex digits, wherever it is.
	#[test]
	fn finds_percent_encoding() {
		use super::contains_percent_encoding;

		for s in ["%41", "a%4a", "a%fFb", "%%41", "é%41", "%4%41"] {
			assert!(contains_percent_encoding(s), "{s}");
		}
		for s in ["", "%", "%4", "a%4", "%4g", "%g4", "100%", "4%é1", "%4é"] {
			assert!(!contains_percent_encoding(s), "{s}");
		}
	}

	#[test]
	fn cached_destination_ends_match_independent_scans() {
		use crate::{Input, context::Context, scope::Scope};

		for text in [
			"path/[outer](one/[inner](two.))/end)",
			"path/[outer](one/[inner](two.) trailing",
			"path/[outer](one/[inner](two",
			"path/[empty]()/[unicode](é)/end)",
		] {
			let cold = Context::default().with_scope(Scope::MaskedLinkLink);
			let mut warm = cold.clone();
			warm.masked_destinations = Some(std::rc::Rc::default());
			super::link_chars(&mut Input::from(text), &warm).unwrap();
			for (open, _) in text.match_indices("](") {
				let mut cursor = Input::from(text);
				cursor.advance(open + 2);
				let mut independent = cursor;
				let expected = super::link_chars(&mut independent, &cold);
				assert_eq!(
					warm.masked_destinations
						.as_ref()
						.unwrap()
						.borrow()
						.run_ends
						.get(&cursor.start),
					Some(&independent.start),
					"{text}"
				);
				let fuel = warm.remaining_fuel().get();
				assert_eq!(super::link_chars(&mut cursor, &warm), expected);
				assert_eq!(cursor, independent);
				assert_eq!(warm.remaining_fuel().get(), fuel - 1);
			}
		}
	}

	/// A destination scanned before one that contains it is not read again, and the outer run
	/// ends where it would have had it read everything itself.
	#[test]
	fn destinations_scanned_innermost_first_match_independent_scans() {
		use crate::{Input, context::Context, scope::Scope};

		for text in [
			"path/[outer](one/[inner](two.))/end)",
			"path/[outer](one/[inner](two.) trailing",
			"path/[outer](one/[inner](two",
			"path/[empty]()/[unicode](é)/end)",
			"a[x](b[y](c[z](d",
			"a[x](b[y](c)[z](d e",
			"a[x]((b[y](c))[z](d",
			"a[x]((b[y](c)[z](d",
			"a[x](b[y](c d)[z](e)",
			"a[x]()[y]( [z](a)",
			"a[x](b[y](c[z](d)))e",
			"a[x](b[y](c[z](d))",
			"a[x](b(c[y](d[z](e f",
		] {
			let cold = Context::default().with_scope(Scope::MaskedLinkLink);
			let mut warm = cold.clone();
			warm.masked_destinations = Some(std::rc::Rc::default());

			let starts = text.rmatch_indices("](").map(|(open, _)| open + 2);
			for start in starts.chain([0]) {
				let mut cursor = Input::from(text);
				cursor.advance(start);
				let mut independent = cursor;
				let expected = super::link_chars(&mut independent, &cold);
				assert_eq!(
					super::link_chars(&mut cursor, &warm),
					expected,
					"{text} at {start}"
				);
				assert_eq!(cursor, independent, "{text} at {start}");
				// each scan leaves its own end for the ones around it
				assert_eq!(
					warm.masked_destinations
						.as_ref()
						.unwrap()
						.borrow()
						.run_ends
						.get(&start),
					Some(&cursor.start),
					"{text} at {start}"
				);
			}
		}
	}

	/// A scan takes a run it holds from what is already known rather than reading it again, which
	/// is what keeps a run of nested destinations linear whichever way round they are tried. The
	/// ends given here are not the real ones, so the scan only agrees with them if it never looks.
	#[test]
	fn known_run_ends_are_not_read_again() {
		use rustc_hash::FxHashMap;

		use crate::{Input, context::Context, scope::Scope};

		let context = Context::default().with_scope(Scope::MaskedLinkLink);
		let scan = |text: &'static str, known: (usize, usize)| {
			let mut input = Input::from(text);
			let mut ends = FxHashMap::from_iter([known]);
			super::scan_link_chars(&mut input, &context, usize::MAX, Some(&mut ends)).unwrap();
			input.start
		};

		// The group holds a space, so it is unclosed and the run really ends at the space. Told
		// that the run inside it ends at the `)`, the scan steps over the group whole.
		assert_eq!(scan("a](b c)d", (3, 6)), 8);
		// The group closes, so the run really ends with the text. Told that the run inside it
		// ends short of the `)`, the scan ends there too.
		assert_eq!(scan("a](bc)d", (3, 4)), 4);
		// only a `(` after a `]` begins a destination, so nothing is known about any other
		assert_eq!(scan("a.(bc)d", (3, 4)), 7);
	}

	#[test]
	fn valid_url() {
		let s = "https://wnelson.dev";
		let res = validate(s);
		assert_eq!(res, Some(Url::parse(s).unwrap().into()));
	}

	#[test]
	fn percent_encoded_domain() {
		let s = "https://%64%69%73%63%6F%72%64%2E%67%67";
		let res = validate(s);
		assert_eq!(res, None);
	}

	#[test]
	fn single_slash() {
		let s = "https:/wnelson.dev";
		let res = validate(s);
		assert_eq!(res, None);
	}

	#[test]
	fn no_slash() {
		let s = "https:wnelson.dev";
		let res = validate(s);
		assert_eq!(res, None);
	}

	/// Each of the client's own surfaces is a `dev` domain.
	#[test]
	fn dev_domains() {
		for s in DEV_URLS {
			assert_eq!(validate(s), Some(Url::parse(s).unwrap().into()), "{s}");
		}

		assert_eq!(validate("dev://nonsense/foo"), None);
	}

	/// A special scheme's path can't hold a backslash, but a `dev` one keeps it as written.
	#[test]
	fn backslash_in_path() {
		assert_eq!(validate("https://wnelson.dev/foo\\bar"), None);

		let s = "dev://branch/foo\\bar";
		assert_eq!(validate(s), Some(Url::parse(s).unwrap().into()));
	}

	/// A `dev` URL for each surface the client routes.
	const DEV_URLS: [&str; 4] = [
		"dev://branch/main",
		"dev://experiment/foo",
		"dev://playground/mana",
		"dev://devtools/shop_collectibles",
	];

	/// Without [`crate::Options::dev_links`] a `dev` URL is not a URL at all.
	#[test]
	fn dev_scheme_needs_dev_links() {
		let without_dev = false;

		for s in DEV_URLS {
			assert_eq!(parse_and_validate_url(s, without_dev), None, "{s}");
		}

		// Only `dev` is gated.
		assert_eq!(
			parse_and_validate_url("https://wnelson.dev", without_dev),
			Some(Url::parse("https://wnelson.dev").unwrap().into())
		);
		assert_eq!(
			parse_and_validate_url("mailto:tim@apple.com", without_dev),
			Some(Url::parse("mailto:tim@apple.com").unwrap().into())
		);
	}

	#[test]
	fn invalid_scheme() {
		let s = "foo://bar/baz";
		let res = validate(s);
		assert_eq!(res, None);
	}

	#[test]
	fn suspicious_whitespace() {
		let s = "https://wnelson.dev/foo\u{1160}bar";
		let res = validate(s);
		assert_eq!(res, None);
	}

	#[test]
	fn schemaless_domain() {
		let s = "discord.gg/foo";
		let res = validate(s);
		assert_eq!(
			res,
			Some(Url::parse("https://discord.gg/foo").unwrap().into())
		);
	}

	#[test]
	fn non_schemaless_domain() {
		let s = "discard.gg/foo";
		let res = validate(s);
		assert_eq!(res, None);
	}

	/// The paths a schemaless domain carries.
	#[test]
	fn schemaless_paths() {
		for s in [
			// an invite or template code, which is all these domains serve
			"discord.gg/discord-developers",
			"discord.new/abc",
			// the app paths, on either domain and any allowed subdomain
			"discord.com/invite/abc",
			"discord.com/channels/1/2/3",
			"discord.com/channels/@me/2",
			"discord.com/shop?tab=orbs",
			"discord.com/invite/abc?event=1",
			"discordapp.com/quests/1",
			"canary.discord.com/quests/1",
			"ptb.discordapp.com/users/1",
			"www.discord.com/games/1/a-slug",
			// no deployment subdomain on these hosts
			"www.discord.gg/abc",
			"www.discord.new/abc",
		] {
			assert_eq!(
				validate(s),
				Some(Url::parse(&format!("https://{s}")).unwrap().into()),
				"{s}"
			);
		}
	}

	/// A path the client does not route is not worth linking without a scheme.
	#[test]
	fn schemaless_path_must_be_one_the_client_routes() {
		for s in [
			"discord.com/developers/docs",
			// the bare host names the site rather than linking to anything in it
			"discord.com",
			"discord.com/",
			"www.discordapp.com",
			// `/shop` has to end the path segment, or the link points somewhere else entirely
			"discord.com/shopping-cart",
			// an invite code is one segment of code characters and nothing else
			"discord.gg/abc/def",
			"discord.gg/a%2Fb",
			"discord.gg",
			// `/invite` is a discord.com path, not a discord.gg one
			"discord.gg/invite/abc",
		] {
			assert_eq!(validate(s), None, "{s}");
		}
	}

	/// The host has to be the domain, not merely start with it: `discord.com` is a prefix of
	/// `discord.company.com`.
	#[test]
	fn schemaless_host_must_be_the_domain() {
		for s in [
			"discord.company.com/invite/abc",
			"discord.gg.evil.com/abc",
			"discord.comfy/invite/abc",
			// a subdomain is only ever one the domain allows
			"evil.discord.com/invite/abc",
			"canary.discord.gg/abc",
			"ptb.discord.new/abc",
			// credentials and ports put the reader somewhere other than where the text reads
			"discord.com:8080/invite/abc",
			"discord.com@evil.com/invite/abc",
		] {
			assert_eq!(validate(s), None, "{s}");
		}
	}

	/// Path filtering applies only to a link written without a scheme.
	#[test]
	fn a_scheme_needs_no_path_filter() {
		for s in [
			"https://discord.com/developers/docs",
			"http://discord.com/shopping-cart",
			"https://discord.company.com/anything",
		] {
			assert_eq!(validate(s), Some(Url::parse(s).unwrap().into()), "{s}");
		}
	}

	/// A plain link byte is skipped without asking whether it ends the scope, so it must not be
	/// able to.
	#[test]
	fn plain_link_bytes_end_no_scope() {
		use crate::{bytes::ByteSet, scope::ScopeSet};

		let mut boundaries = ByteSet::default();
		for scope in ScopeSet::all() {
			scope.insert_boundary_bytes(&mut boundaries);
		}
		for byte in boundaries.iter() {
			assert!(!super::is_plain_link_byte(byte), "{:?}", char::from(byte));
		}
	}

	/// A link records the syntax it was written with, and serializes it as `kind`, and whether its
	/// URL was in angle brackets, as `bracketed`.
	#[test]
	fn links_record_their_kind() {
		use super::LinkKind;
		use crate::{
			Options,
			node::{Block, Inline},
			parse,
		};

		for (s, kind, name, bracketed) in [
			("https://discord.com", LinkKind::Detected, "detected", false),
			("discord.gg/abc", LinkKind::Detected, "detected", false),
			("<https://discord.com>", LinkKind::Auto, "auto", true),
			("<discord.gg/abc>", LinkKind::Auto, "auto", true),
			("<tim@apple.com>", LinkKind::Contact, "contact", true),
			("<+1 800 588 2300>", LinkKind::Contact, "contact", true),
			(
				"[text](https://discord.com)",
				LinkKind::Masked,
				"masked",
				false,
			),
			(
				"[text](https://discord.com \"title\")",
				LinkKind::Masked,
				"masked",
				false,
			),
			(
				"[text](<https://discord.com>)",
				LinkKind::Masked,
				"masked",
				true,
			),
			("[text](<discord.gg/abc>)", LinkKind::Masked, "masked", true),
			(
				"[text](<https://discord.com> \"title\")",
				LinkKind::Masked,
				"masked",
				true,
			),
		] {
			let blocks = parse::<()>(s, Options::default()).expect("unable to parse");
			let [block] = blocks.as_slice() else {
				panic!("{s:?} is {blocks:?}");
			};
			let Block::Paragraph(content) = &block.value else {
				panic!("{s:?} is {blocks:?}");
			};
			let [link] = content.as_slice() else {
				panic!("{s:?} is {blocks:?}");
			};
			let Inline::Link(link) = &link.value else {
				panic!("{s:?} is {blocks:?}");
			};
			assert_eq!(link.kind, kind, "{s:?}");
			assert_eq!(link.bracketed, bracketed, "{s:?}");
			let json = serde_json::to_value(link).unwrap();
			assert_eq!(json["kind"], name, "{s:?}");
			assert_eq!(json["bracketed"], bracketed, "{s:?}");
		}
	}

	#[test]
	fn app_paths_are_sorted() {
		assert!(super::APP_PATHS.is_sorted());
	}

	/// A delimiter run at the end of a URL that closes nothing is part of the URL, as a path
	/// ending in `_` is.
	#[test]
	fn unmatched_trailing_delimiter_stays_in_the_url() {
		use super::Link;
		use crate::node::Inline;
		use crate::test_utils::inline_content;
		use crate::{link, spanned_vec, text};

		for s in [
			"https://example.com/abc_",
			"https://example.com/abc__",
			"https://example.com/abc*",
			"https://example.com/abc**",
			"https://example.com/abc~~",
			"https://example.com/abc||",
			"https://example.com/a_b_",
		] {
			let expected = Inline::Link(Box::new(Link {
				kind: super::LinkKind::Detected,
				bracketed: false,
				url: s.parse().unwrap(),
				text: None,
				title: None,
			}));
			assert_eq!(inline_content(s), spanned_vec![expected], "{s}");
		}

		assert_eq!(
			inline_content("see https://example.com/abc_ here"),
			spanned_vec![
				text!("see "),
				link!("https://example.com/abc_"),
				text!(" here")
			]
		);
		assert_eq!(
			inline_content("discord.com/channels/1/2_"),
			spanned_vec![link!(
				kind = Detected,
				"https://discord.com/channels/1/2_",
				[text!("discord.com/channels/1/2_")]
			)]
		);
		// an invite code cannot hold a `_`, so this is no invite at all, as `discord.gg/abc$` is
		// not, rather than a link to a different one
		assert_eq!(
			inline_content("discord.gg/abc_"),
			spanned_vec![text!("discord.gg/abc_")]
		);
		// the run is the URL's, and the punctuation after it still is not
		assert_eq!(
			inline_content("https://example.com/abc_."),
			spanned_vec![link!("https://example.com/abc_"), text!(".")]
		);
		// a run after a URL opens nothing, so two URLs on a line keep theirs rather than wrapping
		// what is between them
		assert_eq!(
			inline_content("https://example.com/a_ https://example.com/b_"),
			spanned_vec![
				link!("https://example.com/a_"),
				text!(" "),
				link!("https://example.com/b_")
			]
		);
	}

	/// A delimiter run after a URL that does close something still closes it.
	#[test]
	fn trailing_delimiter_that_closes_a_modifier_leaves_the_url() {
		use crate::test_utils::inline_content;
		use crate::{bold, italic, link, spanned_vec, spoiler, strikethrough, text, underline};

		for (s, expected) in [
			(
				"_https://example.com/abc_",
				spanned_vec![italic!(link!("https://example.com/abc"))],
			),
			(
				"__https://example.com/abc__",
				spanned_vec![underline!(link!("https://example.com/abc"))],
			),
			(
				"**https://example.com/abc**",
				spanned_vec![bold!(link!("https://example.com/abc"))],
			),
			(
				"~~https://example.com/abc~~",
				spanned_vec![strikethrough!(link!("https://example.com/abc"))],
			),
			(
				"||https://example.com/abc||",
				spanned_vec![spoiler!(link!("https://example.com/abc"))],
			),
			(
				"_see https://example.com/abc_ here",
				spanned_vec![
					italic!(text!("see "), link!("https://example.com/abc")),
					text!(" here")
				],
			),
			// one `_` closes the italic, and the other is left over as text rather than taken back
			(
				"_https://example.com/abc__",
				spanned_vec![italic!(link!("https://example.com/abc")), text!("_")],
			),
			// the URL's own run is not taken for an opener, so the italic still closes after it
			(
				"_https://example.com/abc_ b_",
				spanned_vec![italic!(link!("https://example.com/abc")), text!(" b_")],
			),
		] {
			assert_eq!(inline_content(s), expected, "{s}");
		}
	}

	/// The lossless tree takes the run into the URL too, and still writes back what was written.
	#[test]
	fn unmatched_trailing_delimiter_round_trips_losslessly() {
		use crate::{Options, parse_lossless};

		for s in [
			"https://example.com/abc_",
			"see https://example.com/abc__ and _https://example.com/x_",
		] {
			let node = parse_lossless(s, Options::default()).expect("unable to parse");
			assert_eq!(node.to_string(), s);
		}
	}
}
