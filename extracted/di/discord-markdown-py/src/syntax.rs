use std::{fmt::Debug, hash::Hash, sync::LazyLock};

use enumset::{EnumSet, EnumSetType, enum_set, enum_set_difference};

#[cfg(doc)]
use super::{
	node::{Block, Inline},
	scope::Scope,
};

use super::{
	Input,
	bytes::ByteSet,
	node::{
		block::{heading, list, quote, subtext},
		inline::{code, code_block, emoji, link, mention, timestamp},
	},
};

/// One way of writing markup, which a caller can enable or disable on its own.
///
/// Several syntaxes can produce the same node: [`Syntax::MaskedLink`], [`Syntax::DetectedLink`],
/// [`Syntax::AutoLink`] and [`Syntax::ContactLink`] all produce an [`Inline::Link`]. Groups such
/// as [`Syntax::LINKS`] name the usual sets.
///
/// How each is recognized varies: [`Syntax::INLINE`] and [`Syntax::BLOCK`] have parsers, tried in
/// [`Syntax::PARSE_ORDER`], while [`Syntax::MODIFIERS`] are resolved from delimiters after the
/// parse (see [`crate::range`]).
///
/// Each discriminant is the syntax's bit in a [`SyntaxSet`], which the bindings take as an integer
/// (see [`crate::Options::from_flags`]). Those bits are public: never renumber a syntax, and give a
/// new one the next free bit, whatever its place in the parse order. Bit 30 is
/// [`crate::Options::DEV_LINKS`], and a syntax numbered into it fails to compile, so today there is
/// no free bit: a new syntax needs wider flags.
#[derive(EnumSetType, Debug, PartialOrd, Ord, Hash)]
#[cfg_attr(
	feature = "serde",
	derive(serde::Serialize, serde::Deserialize),
	serde(rename_all = "snake_case"),
	enumset(serialize_repr = "list")
)]
pub enum Syntax {
	// inline
	/// `<:name:id>` or `<a:name:id>`
	CustomEmoji = 0,
	/// `:smile:`
	ColonEmoji = 1,
	/// A unicode emoji written as itself.
	UnicodeEmoji = 2,
	/// `[text](url "title")`
	MaskedLink = 3,
	/// A URL in running text, like `https://discord.com`.
	DetectedLink = 4,
	/// `<https://discord.com>`
	AutoLink = 5,
	/// A phone number or email address in angle brackets, like `<+1 555 0100>`.
	ContactLink = 6,
	/// `<@id>`
	UserMention = 7,
	/// `<#id>`
	ChannelMention = 8,
	/// `<@&id>`
	RoleMention = 9,
	/// `<@$id>`
	GameMention = 10,
	/// `</name:id>`
	CommandMention = 11,
	/// `@everyone`
	EveryoneMention = 12,
	/// `@here`
	HereMention = 13,
	/// `<id:home>` and the other fixed client destinations.
	StaticMention = 14,
	/// `<t:1234567890:R>`
	Timestamp = 15,
	/// ```` ``` ````
	CodeBlock = 16,
	/// `` `code` ``
	Code = 17,
	/// ``` ``code`` ```, which can hold a single backtick.
	DoubleCode = 18,
	// modifiers
	/// `**bold**`
	Bold = 19,
	/// `*italic*`
	AsteriskItalic = 20,
	/// `_italic_`
	UnderscoreItalic = 21,
	/// `__underline__`
	Underline = 22,
	/// `~~strikethrough~~`
	Strikethrough = 23,
	/// `||spoiler||`
	Spoiler = 24,
	// block
	/// `# heading`
	Heading = 25,
	/// `- item` or `1. item`
	List = 26,
	/// `> quote`, one line at a time.
	Quote = 27,
	/// `>>> quote`, quoting everything after it.
	MultilineQuote = 28,
	/// `-# subtext`
	Subtext = 29,
}

/// What its first byte says of the syntax an input could begin with.
#[derive(Clone, Copy)]
struct FirstByte {
	/// See [`Syntax::starting_with`].
	starts: SyntaxSet,
	/// See [`Syntax::may_parse_at`].
	parses: SyntaxSet,
}

static FIRST_BYTES: LazyLock<[FirstByte; 256]> = LazyLock::new(|| {
	let mut table = [FirstByte {
		starts: SyntaxSet::empty(),
		// a syntax with no parser of its own is not turned away by any byte
		parses: Syntax::MODIFIERS,
	}; 256];
	// what `Syntax::starts_at` gates parses where it starts
	for syntax in Syntax::INLINE {
		let mut bytes = ByteSet::default();
		syntax.insert_first_bytes(&mut bytes);
		for byte in bytes.iter() {
			let first = &mut table[usize::from(byte)];
			first.starts |= syntax;
			first.parses |= syntax;
		}
	}
	for syntax in Syntax::BLOCK {
		let mut bytes = ByteSet::default();
		syntax.insert_line_first_bytes(&mut bytes);
		for byte in bytes.iter() {
			table[usize::from(byte)].parses |= syntax;
		}
	}
	for (byte, first) in (0..=u8::MAX).zip(&mut table) {
		if emoji::unicode::may_start_with(byte) {
			first.parses |= Syntax::UnicodeEmoji;
		}
	}
	table
});

/// A collection of [`Syntax`]es.
///
/// A strict definition of inline/block syntax might preclude block elements (like the heading) from
/// appearing inside inline elements (like the italics). We are explicitly less strict because, for
/// example, it is more intuitive to italicize a large chunk of content by surrounding the entire
/// thing in italics rather than italicizing each block individually.
///
/// ```md
/// _
/// # foo
/// _
/// ```
///
/// cbindgen:ignore
pub type SyntaxSet = EnumSet<Syntax>;

impl Syntax {
	/// Syntaxes parsed within a line.
	///
	/// Inline syntax can appear anywhere, although a top-level inline node will get wrapped in a
	/// [`Block::Paragraph`] which is the base "block" node.
	pub const INLINE: SyntaxSet = enum_set!(
		Self::CustomEmoji
			| Self::ColonEmoji
			| Self::UnicodeEmoji
			| Self::MaskedLink
			| Self::DetectedLink
			| Self::AutoLink
			| Self::ContactLink
			| Self::UserMention
			| Self::ChannelMention
			| Self::RoleMention
			| Self::GameMention
			| Self::CommandMention
			| Self::EveryoneMention
			| Self::HereMention
			| Self::StaticMention
			| Self::Timestamp
			| Self::CodeBlock
			| Self::Code
			| Self::DoubleCode
	);

	/// The syntaxes that [`Self::starts_at`] can accept: those with an opener, which is every
	/// inline syntax but a unicode emoji. None of them parses where it does not start.
	pub const OPENED: SyntaxSet = {
		let inline = Self::INLINE;
		let unopened = enum_set!(Self::UnicodeEmoji);
		enum_set_difference!(inline, unopened)
	};

	/// Syntaxes that wrap inline content, recorded as delimiters and resolved after the parse.
	///
	/// A modifier wraps only inline content. Covering several blocks, it splits into a fragment
	/// inside each -- so `*1. foo\n2. bar*` is a list of two italics. See [`Inline::modifier_kind`].
	pub const MODIFIERS: SyntaxSet = enum_set!(
		Self::Bold
			| Self::AsteriskItalic
			| Self::UnderscoreItalic
			| Self::Underline
			| Self::Strikethrough
			| Self::Spoiler
	);

	/// Syntaxes parsed only at the start of a line.
	pub const BLOCK: SyntaxSet =
		enum_set!(Self::Heading | Self::List | Self::Quote | Self::MultilineQuote | Self::Subtext);

	/// Every way of writing an emoji.
	pub const EMOJI: SyntaxSet =
		enum_set!(Self::CustomEmoji | Self::ColonEmoji | Self::UnicodeEmoji);

	/// Every way of writing a link.
	pub const LINKS: SyntaxSet =
		enum_set!(Self::MaskedLink | Self::DetectedLink | Self::AutoLink | Self::ContactLink);

	/// Every way of writing a mention.
	pub const MENTIONS: SyntaxSet = enum_set!(
		Self::UserMention
			| Self::ChannelMention
			| Self::RoleMention
			| Self::GameMention
			| Self::CommandMention
			| Self::EveryoneMention
			| Self::HereMention
			| Self::StaticMention
	);

	/// Every syntax written between `<` and `>`, which cannot match where no `>` follows.
	pub const ANGLE_BRACKETED: SyntaxSet = enum_set!(
		Self::CustomEmoji
			| Self::AutoLink
			| Self::ContactLink
			| Self::UserMention
			| Self::ChannelMention
			| Self::RoleMention
			| Self::GameMention
			| Self::CommandMention
			| Self::StaticMention
			| Self::Timestamp
	);

	/// Both ways of writing inline code.
	pub const CODE_SPANS: SyntaxSet = enum_set!(Self::Code | Self::DoubleCode);

	/// Both ways of writing an italic.
	pub const ITALIC: SyntaxSet = enum_set!(Self::AsteriskItalic | Self::UnderscoreItalic);

	/// Both ways of writing a quote.
	pub const QUOTES: SyntaxSet = enum_set!(Self::Quote | Self::MultilineQuote);

	/// The groups the bindings name alongside each syntax's own flag, by the name they give them.
	pub const GROUPS: [(&'static str, SyntaxSet); 6] = [
		("EMOJI", Self::EMOJI),
		("LINKS", Self::LINKS),
		("MENTIONS", Self::MENTIONS),
		("CODE_SPANS", Self::CODE_SPANS),
		("ITALIC", Self::ITALIC),
		("QUOTES", Self::QUOTES),
	];

	/// The name the bindings give this syntax's flag: the variant in upper snake case, e.g.
	/// `CUSTOM_EMOJI`.
	#[must_use]
	pub fn flag_name(self) -> String {
		let mut name = String::new();
		for (i, ch) in format!("{self:?}").chars().enumerate() {
			if i > 0 && ch.is_ascii_uppercase() {
				name.push('_');
			}
			name.push(ch.to_ascii_uppercase());
		}
		name
	}

	/// The order the parser tries [`Syntax::INLINE`] and [`Syntax::BLOCK`] in, kept apart from the
	/// bit numbering so that a new syntax can go anywhere in it.
	///
	/// The order matters where syntaxes share an opener: a custom emoji, an auto link, a contact
	/// link, most mentions and a timestamp all begin with `<`, and the first to match wins.
	pub const PARSE_ORDER: [Self; 24] = [
		Self::CustomEmoji,
		Self::ColonEmoji,
		Self::UnicodeEmoji,
		Self::MaskedLink,
		Self::DetectedLink,
		Self::AutoLink,
		Self::ContactLink,
		Self::UserMention,
		Self::ChannelMention,
		Self::RoleMention,
		Self::GameMention,
		Self::CommandMention,
		Self::EveryoneMention,
		Self::HereMention,
		Self::StaticMention,
		Self::Timestamp,
		Self::CodeBlock,
		Self::Code,
		Self::DoubleCode,
		Self::Heading,
		Self::List,
		Self::Quote,
		Self::MultilineQuote,
		Self::Subtext,
	];

	/// Whether `input` begins with whatever begins this syntax. Running text stops wherever an
	/// allowed syntax could begin, so that its parser gets a chance there.
	///
	/// False for syntax with no such opener: modifiers, which the inline parser records as
	/// delimiters instead, unicode emoji, which text checks for itself, and block syntax, which
	/// only begins a line.
	#[must_use]
	pub fn starts_at(self, input: &Input) -> bool {
		match self {
			Self::MaskedLink => input.as_bytes().first() == Some(&link::masked::TEXT_OPENER),
			Self::DetectedLink => link::detection::starts_at(input),
			_ => self
				.opener()
				.is_some_and(|opener| input.starts_with(opener)),
		}
	}

	/// The syntaxes whose parser can match at an input beginning with `byte`.
	///
	/// Every parser of a syntax that [`Self::starts_at`] gates begins by consuming what it checks,
	/// so the others cannot match here. Unicode emoji and block syntax have no such gate, but
	/// each begins with one of a few bytes.
	#[must_use]
	pub fn may_parse_at(byte: u8) -> SyntaxSet {
		FIRST_BYTES[usize::from(byte)].parses
	}

	/// Add every byte that a line of this block syntax can begin with to `bytes`.
	fn insert_line_first_bytes(self, bytes: &mut ByteSet) {
		match self {
			Self::Heading => bytes.extend(heading::MARKER.bytes().next()),
			// its indentation, then its bullet or its number
			Self::List => {
				bytes.extend(u8::try_from(list::INDENT_CHAR));
				bytes.extend(list::UNORDERED_CONTROL_CHARS.bytes());
				bytes.extend(b'0'..=b'9');
			}
			Self::Quote => bytes.extend(u8::try_from(quote::LINE_PREFIX)),
			Self::MultilineQuote => bytes.extend(quote::REST_PREFIX.bytes().next()),
			Self::Subtext => bytes.extend(subtext::PREFIX.bytes().next()),
			_ => {}
		}
	}

	/// The syntaxes that [`Self::starts_at`] can accept at an input beginning with `byte`.
	#[must_use]
	pub fn starting_with(byte: u8) -> SyntaxSet {
		FIRST_BYTES[usize::from(byte)].starts
	}

	/// Add every byte that can begin this syntax, by [`Self::starts_at`], to `bytes`.
	pub fn insert_first_bytes(self, bytes: &mut ByteSet) {
		match self {
			Self::MaskedLink => bytes.insert(link::masked::TEXT_OPENER),
			Self::DetectedLink => link::detection::insert_first_bytes(bytes),
			_ => bytes.extend(self.opener().and_then(|opener| opener.bytes().next())),
		}
	}

	/// The one fixed sequence that begins this syntax, for the syntax that has one.
	fn opener(self) -> Option<&'static str> {
		Some(match self {
			Self::CustomEmoji => emoji::custom::OPEN_DELIMITER,
			Self::ColonEmoji => emoji::colon_delimited::DELIMITER,
			Self::AutoLink | Self::ContactLink => link::auto::OPEN_DELIMITER,
			Self::UserMention => mention::USER_MENTION_OPEN_DELIMITER,
			Self::ChannelMention => mention::CHANNEL_MENTION_OPEN_DELIMITER,
			Self::RoleMention => mention::ROLE_MENTION_OPEN_DELIMITER,
			Self::GameMention => mention::GAME_MENTION_OPEN_DELIMITER,
			Self::CommandMention => mention::command::OPEN_DELIMITER,
			Self::EveryoneMention => mention::EVERYONE,
			Self::HereMention => mention::HERE,
			Self::StaticMention => mention::r#static::PREFIX,
			Self::Timestamp => timestamp::OPEN_DELIMITER,
			Self::CodeBlock => code_block::DELIMITER,
			Self::Code => code::SINGLE_DELIMITER,
			Self::DoubleCode => code::DOUBLE_DELIMITER,
			Self::MaskedLink
			| Self::DetectedLink
			| Self::UnicodeEmoji
			| Self::Bold
			| Self::AsteriskItalic
			| Self::UnderscoreItalic
			| Self::Underline
			| Self::Strikethrough
			| Self::Spoiler
			| Self::Heading
			| Self::List
			| Self::Quote
			| Self::MultilineQuote
			| Self::Subtext => return None,
		})
	}
}

#[cfg(test)]
mod test {
	use super::{Syntax, SyntaxSet};

	/// Every parsed syntax is tried exactly once.
	#[test]
	fn parse_order_covers_parsed_syntax() {
		let order = Syntax::PARSE_ORDER.into_iter().collect::<SyntaxSet>();
		assert_eq!(order.len(), Syntax::PARSE_ORDER.len());
		assert_eq!(order, Syntax::INLINE | Syntax::BLOCK);
	}

	/// The bits are what the bindings send, so they cannot move. Pin a few at either end.
	#[test]
	fn bits_are_stable() {
		assert_eq!(SyntaxSet::from(Syntax::CustomEmoji).as_u32(), 1 << 0);
		assert_eq!(SyntaxSet::from(Syntax::Bold).as_u32(), 1 << 19);
		assert_eq!(SyntaxSet::from(Syntax::Subtext).as_u32(), 1 << 29);
		assert_eq!(SyntaxSet::all().as_u32(), (1 << 30) - 1);
	}

	/// A flag name is unique, and none is taken by a group.
	#[test]
	fn flag_names_are_distinct() {
		assert_eq!(Syntax::CustomEmoji.flag_name(), "CUSTOM_EMOJI");

		let mut names = SyntaxSet::all()
			.iter()
			.map(Syntax::flag_name)
			.chain(Syntax::GROUPS.map(|(name, _)| name.to_owned()))
			.collect::<Vec<_>>();
		let count = names.len();
		names.sort();
		names.dedup();
		assert_eq!(names.len(), count);
	}

	#[test]
	fn sets_partition_every_syntax() {
		assert_eq!(
			SyntaxSet::all(),
			Syntax::INLINE ^ Syntax::BLOCK ^ Syntax::MODIFIERS
		);
	}

	/// The bindings take syntax sets as lists of these names.
	#[cfg(feature = "serde")]
	#[test]
	fn syntaxes_serialize_by_name() {
		let set: SyntaxSet = Syntax::MaskedLink | Syntax::AsteriskItalic;
		assert_eq!(
			serde_json::to_string(&set).expect("a syntax set serializes"),
			r#"["masked_link","asterisk_italic"]"#
		);
	}
}
