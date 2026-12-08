use std::{
	cell::RefCell,
	collections::{HashMap, HashSet},
	fmt::Debug,
	rc::Rc,
};

use enumset::enum_set;

use memchr::memchr2_iter;

use crate::{
	context::fuel::Fuel,
	error::{Fail, PResult},
	range::delim::Offset,
	scope::Scope,
	util::balanced_span,
};

use super::{
	Input,
	node::Element,
	scope::ScopeSet,
	span::Span,
	syntax::{Syntax, SyntaxHints, SyntaxSet},
};

pub mod fuel;
mod syntax;

/// The scopes whose content is a balanced bracket pair, which [`Context::matched_pairs`] skips
/// over whole.
pub const MATCHED_PAIR_SCOPES: ScopeSet = enum_set!(Scope::MaskedLinkText);

/// What one inline loop has learned about the destinations of the masked links in its input.
///
/// Destinations nest, since every `](` inside one opens another, so the masked links a loop tries
/// read the same text again and again. Everything here is keyed by offset, so it holds for one
/// input and one enclosing grammar: [`crate::node::inline::inline`] starts each loop with its own.
#[derive(Debug, Default)]
pub(crate) struct MaskedDestinations {
	/// Where the run of link characters that starts at an offset ends, for the offsets just inside
	/// a `](`. Kept by the scan itself, in [`mod@crate::node::inline::link`].
	pub(crate) run_ends: HashMap<usize, usize>,
	/// Whether a link closes at an offset where its destination's run ended: with a `)`, or with
	/// a title and then one. Every destination left unclosed inside a run ends where that run
	/// does, so they all ask this of the same offset.
	pub(crate) closes: HashMap<usize, bool>,
}

/// Where every bracket pair in one source string closes, for [`Context::matched_pairs`].
///
/// A pair is skipped from inside the scope it could end, and those scopes are tried from every
/// opener: each `[` in a run of them begins a masked link whose text starts by skipping the pair
/// the next `[` opens. Read on its own each skip runs to its close, or to the end of the source
/// when there is none, so a run of openers reads the source once apiece. Pairing the whole source
/// in one pass answers all of them.
///
/// Where an opener's pair closes depends only on the source: counting depth from the opener, the
/// close is the first to bring it back to zero, which is the close a stack of every opener in the
/// source gives it, whatever precedes it.
#[derive(Debug, Default)]
pub(crate) struct BracketPairs {
	/// What [`Self::ends`] was read from: the source's address and length, and the pair's bytes.
	/// The source outlives the parse that holds this, so its address is its identity.
	key: Option<(usize, usize, u8, u8)>,
	/// The offset just past the close of each closed pair, by its opener's offset.
	ends: HashMap<usize, usize>,
}

impl BracketPairs {
	/// The length of the balanced `open`..`close` span that begins `input`, as
	/// [`balanced_span`] finds it.
	fn span(&mut self, input: &Input, open: u8, close: u8) -> Option<usize> {
		let (source, at) = input.position();
		let key = (source.as_ptr() as usize, source.len(), open, close);
		if self.key != Some(key) {
			self.key = Some(key);
			self.ends.clear();
			let bytes = source.as_bytes();
			let mut openers = Vec::new();
			for pos in memchr2_iter(open, close, bytes) {
				if bytes[pos] == open {
					openers.push(pos);
				} else if let Some(opener) = openers.pop() {
					self.ends.insert(opener, pos + 1);
				}
			}
		}
		self.ends.get(&at).map(|end| end - at)
	}
}

/// The amount of fuel [`Options::default`] gives a parse.
///
/// Sized so that content a user can plausibly send finishes with a wide margin, while a
/// pathological input still terminates. Two measurements set it, taken against a release build:
///
/// - Real messages are far below it. The announcement posts in `test_content` need 13–84 fuel.
///   What costs is lines, at 1–2 fuel each, since a run of plain text is a single inline parse no
///   matter how long it is and a link costs a unit or two more to scan. The most a plausible
///   4000-character message needs is about 4k, for one that is nothing but one-character or blank
///   lines: over 10x headroom.
/// - Adversarial input costs more, but about a quarter of it at most. Short lines that each open
///   a delimiter, some before block syntax, burn about 2.6k in about 1ms, and a run of `<` closed
///   by one `>`, each trying an autolink, burns about 4k. The worst 4000-character input known
///   is masked links nested in one another's destinations over a tail of 4-byte characters, all
///   closed by one title and none of them a valid URL, so that every one is validated in turn,
///   followed by a URL whose trailing delimiters send the parse through all four rounds. It
///   burns up to about 12k and takes up to about 40ms, depending on how far into a destination
///   validation has to read.
///
/// Message-length content is bounded by its length as much as by fuel, so the budget is what
/// catches a parse of longer content, or a rule change that brings back backtracking, before it
/// runs away. A parse that runs dry fails outright, so see [`Options::fuel`] for what moving this
/// in either direction costs.
pub const DEFAULT_FUEL: u32 = 50_000;

#[derive(Debug, Clone, Copy)]
pub struct Options {
	/// The syntax the parse recognizes. Anything written in syntax outside this set is text.
	pub syntaxes: SyntaxSet,
	/// Whether a link may carry the `dev` scheme, e.g. `dev://branch/main`. The surfaces it
	/// reaches only exist in some clients.
	///
	/// This is not a [`Syntax`]: every way of writing a link can carry the scheme. Without it a
	/// `dev` URL is not a URL, so every way of writing one is text.
	pub dev_links: bool,
	/// How much work the parse is allowed to do before it gives up with
	/// [`fuel::OutOfFuel`].
	///
	/// One unit of fuel buys one invocation of the inline parser, one line of block content, or
	/// one scan for a URL. Those are the parser's units of backtracking, so the count includes
	/// every attempt that a rule later abandons — which is exactly where pathological input spends
	/// its time. A masked link's bare destination costs a unit more for every 1024 bytes of it
	/// once the link closes, since those can nest and each is then validated whole. Fuel is a
	/// single tank shared by the whole parse, not a per-rule or per-nesting-level allowance, so it
	/// bounds total work rather than depth.
	///
	/// Fuel consumption tracks the parser's running time, but it is not a wall-clock budget. A unit
	/// costs on the order of a quarter of a microsecond in a release build, but a single unit's cost
	/// varies with the input, a unit that validates a destination buys several microseconds
	/// rather than a fraction of one, resolving modifiers is not metered at all (it is linear),
	/// and rule changes move it. Treat a fuel figure as a bound on work, and re-measure after
	/// changing the parser rather than assuming it still buys the same number of milliseconds.
	///
	/// Raising this lets more (or more adversarial) content parse, at the cost of a higher
	/// worst-case time and allocation count per parse. Lowering it caps that worst case more
	/// tightly, at the risk of rejecting legitimate content — a parse that runs dry fails outright
	/// with [`fuel::OutOfFuel`] and returns no partial AST, so a limit set too low is a
	/// correctness bug, not a graceful degradation. Callers running untrusted content under a
	/// latency budget should pick a value by measuring their own corpus and leaving generous
	/// headroom; [`DEFAULT_FUEL`] is that measurement done against Discord's 4000-character
	/// message limit.
	pub fuel: u32,
}

impl Default for Options {
	fn default() -> Self {
		Self {
			syntaxes: SyntaxSet::all(),
			dev_links: true,
			fuel: DEFAULT_FUEL,
		}
	}
}

impl Options {
	/// The bit of [`Options::flags`] that sets [`Options::dev_links`]. The bits below it are
	/// [`Options::syntaxes`], each at its [`Syntax`]'s discriminant.
	///
	/// It sits below the sign bit so that every flag is a positive 32-bit integer, which
	/// JavaScript's bitwise operators and Kotlin's `Int` both keep intact.
	///
	/// Its bit is public, like every syntax's, so it never moves. A syntax given this bit or a
	/// higher one fails to compile; see [`Options::SYNTAX_BITS`].
	pub const DEV_LINKS: u32 = 1 << 30;

	/// The bits of [`Options::flags`] that hold [`Options::syntaxes`]: everything below
	/// [`Options::DEV_LINKS`].
	pub const SYNTAX_BITS: u32 = Self::DEV_LINKS - 1;

	/// Every flag: all syntax, and [`Options::DEV_LINKS`]. These are all the bits below the sign
	/// bit, so there is no room for another syntax without moving to a wider integer.
	pub const ALL_FLAGS: u32 = Self::SYNTAX_BITS | Self::DEV_LINKS;

	/// Options from the integer the bindings take: a [`SyntaxSet`]'s bits plus
	/// [`Options::DEV_LINKS`]. Bits no syntax uses are ignored, so `u32::MAX` allows everything
	/// this version knows of.
	///
	/// Zero allows everything too, like [`Options::ALL_FLAGS`]: a parse with no syntax at all is
	/// just text, so zero is free to mean the default instead. Since unused bits are ignored, flags
	/// holding only those count as zero.
	#[must_use]
	pub fn from_flags(flags: u32, fuel: u32) -> Self {
		let flags = match flags & Self::ALL_FLAGS {
			0 => Self::ALL_FLAGS,
			flags => flags,
		};
		Self {
			// only the syntax bits, so `DEV_LINKS` could never be read as a syntax even if one
			// were given its bit
			syntaxes: SyntaxSet::from_u32_truncated(flags & Self::SYNTAX_BITS),
			dev_links: flags & Self::DEV_LINKS != 0,
			fuel,
		}
	}

	/// These options' flags; see [`Options::from_flags`].
	#[must_use]
	pub fn flags(&self) -> u32 {
		let dev_links = if self.dev_links { Self::DEV_LINKS } else { 0 };
		self.syntaxes.as_u32() | dev_links
	}
}

// Every syntax's bit has to sit below `DEV_LINKS`, or the two would share a bit in the flags the
// bindings send. `bit_width` is one past the highest discriminant, so this fails to compile as soon
// as a syntax is numbered into `DEV_LINKS` or above.
const _: () = assert!(
	SyntaxSet::bit_width() <= Options::DEV_LINKS.trailing_zeros(),
	"a `Syntax` discriminant reaches `Options::DEV_LINKS`: there are no free flag bits left, so \
	 adding a syntax means widening the flags, not taking this bit"
);

// `ALL_FLAGS` stays a positive `i32`, as JavaScript and Kotlin need.
const _: () = assert!(Options::ALL_FLAGS <= i32::MAX as u32);

/// An inline parse context which controls how child parsers handle child and terminal content.
///
/// As we descend the parse tree, context accumulates disabled syntax and global terminals based on
/// each [`Scope`]. This is essential for 2 purposes:
///
/// 1. Parent scopes can control what syntax is enabled inside them.
/// 2. Parent scopes can get terminated rather than beginning a new node.
///
/// As context descends, each [`Scope::disabled_syntaxes`] is subtracted from the parent
/// [`Context::syntaxes`]. This ensures that the allowed syntax only becomes more restrictive.
///
/// Each scope is accumulated in a [`ScopeSet`], whose terminal sequences [`Context::at_terminal`]
/// checks.
#[derive(Debug, Clone)]
pub struct Context {
	/// The scope being parsed.
	pub scope: Scope,
	/// Syntax allowed in this scope, derived from all enclosing scopes.
	pub syntaxes: SyntaxSet,
	/// See [`Options::dev_links`].
	pub dev_links: bool,
	// This struct is huge so we reference count it to keep it off the stack and reduce allocations
	pub hints: Rc<SyntaxHints>,
	/// The depth of the innermost enclosing list, used to implement a cap to list depth. This is
	/// 1-indexed for lists — an unnested list is at depth 1 — and is 0 when not inside a list at
	/// all.
	///
	/// This is a `u8` because the maximum is [`crate::node::block::list::MAX_DEPTH`].
	pub list_depth: u8,
	parents: ScopeSet,
	/// Shared by every context of a parse, including the ones [`Context::fresh`] hands out, so that
	/// the budget covers the parse as a whole rather than resetting per scope. See
	/// [`Context::remaining_fuel`].
	fuel: Fuel,
	/// See [`Context::matched_nothing`].
	unmatched_delims: Rc<HashSet<Offset>>,
	/// See [`MaskedDestinations`]. Installed for one inline loop, and handed on only to the
	/// destination that loop's masked links scan, so its offsets refer to one input and one
	/// enclosing grammar.
	pub(crate) masked_destinations: Option<Rc<RefCell<MaskedDestinations>>>,
	/// See [`BracketPairs`]. Installed by the outermost parser a context is handed to, with
	/// [`Context::with_bracket_pairs`], and shared by every context derived inside it, so it lives
	/// for one call on one source.
	bracket_pairs: Option<Rc<RefCell<BracketPairs>>>,
}

impl Context {
	/// Create a new context from the specified options.
	#[must_use]
	pub fn new(options: Options) -> Self {
		Self {
			scope: Scope::None,
			syntaxes: options.syntaxes,
			dev_links: options.dev_links,
			hints: Rc::new(SyntaxHints::default()),
			list_depth: 0,
			parents: ScopeSet::new(),
			fuel: Fuel::new(options.fuel),
			unmatched_delims: Rc::new(HashSet::new()),
			masked_destinations: None,
			bracket_pairs: None,
		}
	}

	/// This context, sharing one [`BracketPairs`] with every context derived from the result. A
	/// context that already shares one is returned as it is, so only the outermost parser of a
	/// call starts one.
	#[must_use]
	pub(crate) fn with_bracket_pairs(&self) -> Self {
		Self {
			bracket_pairs: Some(self.bracket_pairs.clone().unwrap_or_default()),
			..self.clone()
		}
	}

	#[must_use]
	pub fn with_unmatched_delims(self, unmatched: &HashSet<Offset>) -> Self {
		let unmatched_delims = Rc::new(self.unmatched_delims.union(unmatched).copied().collect());

		Self {
			unmatched_delims,
			masked_destinations: None,
			bracket_pairs: None,
			..self
		}
	}

	/// Whether the delimiter run at `offset` is one that an earlier parse found to match nothing,
	/// and so is not a delimiter at all. Only two kinds are ever recorded, which never start at the
	/// same offset:
	///
	/// - a run read before block syntax, as in `*1. foo`, whose line is a paragraph; see
	///   [`crate::range::delim::opener`];
	/// - a run straight after a detected URL, as in `https://example.com/abc_`, which belongs to
	///   that URL; see [`crate::node::inline::link`].
	#[must_use]
	pub fn matched_nothing(&self, offset: Offset) -> bool {
		self.unmatched_delims.contains(&offset)
	}

	/// This parse's fuel tank, started at [`Options::fuel`]. The inline parser spends a unit per
	/// invocation, the block parser a unit per line, and the link parsers a unit per scan for a
	/// URL, plus what a long masked destination costs to validate.
	///
	/// This is how a caller measures what its own corpus costs, which is what picking a value for
	/// [`Options::fuel`] rests on. [`crate::parse`] builds its context internally, so measuring
	/// means driving the parser directly and keeping a handle on the context — every context
	/// derived from it draws down the same tank, so the one here still reflects the whole parse
	/// when it finishes:
	///
	/// ```
	/// # use discord_markdown::{Input, context::{Context, Options}, node::block};
	/// let options = Options::default();
	/// let context = Context::new(options);
	///
	/// let mut input = Input::from("**hello** world");
	/// let result = block::block::<()>(&mut input, &context);
	///
	/// assert!(result.is_ok() && input.is_empty());
	/// println!("used {} fuel", options.fuel - context.remaining_fuel().get());
	/// ```
	#[must_use]
	pub fn remaining_fuel(&self) -> &Fuel {
		&self.fuel
	}

	/// Create a new context with a deeper list level.
	#[must_use]
	pub fn with_deeper_list(&self) -> Context {
		Context {
			list_depth: self.list_depth + 1,
			..self.clone()
		}
	}

	/// Create a new context by entering `scope`. This will subtract the
	/// [`Scope::disabled_syntaxes`] from the current allowed syntax.
	#[must_use]
	pub fn with_scope(self, scope: Scope) -> Context {
		Context {
			masked_destinations: if scope == Scope::MaskedLinkLink {
				self.masked_destinations
			} else {
				None
			},
			scope,
			syntaxes: self.syntaxes - scope.disabled_syntaxes(),
			parents: self.parents | self.scope,
			..self
		}
	}

	#[must_use]
	pub fn with_hints(&self, input: &Input) -> Self {
		if !self.hints.any_unknown() {
			return self.clone();
		}

		let hints = self.hints.for_syntaxes(self.syntaxes, input);

		Self {
			hints: Rc::new(hints),
			..self.clone()
		}
	}

	/// Create a fresh context with the same allowed syntax but reset all scope state. It still
	/// draws from this parse's fuel tank.
	#[must_use]
	pub fn fresh(&self) -> Self {
		Self {
			scope: Scope::None,
			syntaxes: self.syntaxes,
			dev_links: self.dev_links,
			hints: Rc::new(SyntaxHints::default()),
			list_depth: 0,
			parents: ScopeSet::new(),
			fuel: self.fuel.clone(),
			unmatched_delims: Rc::clone(&self.unmatched_delims),
			masked_destinations: None,
			// what a fresh context reads is often a string built for it, not this parse's source
			bracket_pairs: None,
		}
	}

	/// Parse any allowed inline syntax in the current context, with the syntax it was written with
	/// outside its children. Modifiers are not among them: they are recorded as delimiters and
	/// resolved afterwards; see [`crate::range`].
	///
	/// # Errors
	/// If no allowed inline syntax begins the input.
	pub fn allowed_inline_syntax<'data, S: Span>(
		&self,
		input: &mut Input<'data>,
	) -> PResult<(Element<'data, S>, S::Syntax)> {
		self.first_syntax(input, self.syntaxes & Syntax::INLINE)
	}

	/// Parse any allowed block syntax in the current context, as [`Self::allowed_inline_syntax`].
	///
	/// # Errors
	/// If no allowed block syntax begins the input.
	pub fn allowed_block_syntax<'data, S: Span>(
		&self,
		input: &mut Input<'data>,
	) -> PResult<(Element<'data, S>, S::Syntax)> {
		self.first_syntax(input, self.syntaxes & Syntax::BLOCK)
	}

	/// The first of `syntaxes`, in [`Syntax::PARSE_ORDER`], that parses here.
	fn first_syntax<'data, S: Span>(
		&self,
		input: &mut Input<'data>,
		syntaxes: SyntaxSet,
	) -> PResult<(Element<'data, S>, S::Syntax)> {
		let syntaxes = match input.as_bytes().first() {
			Some(&first) => syntaxes & Syntax::may_parse_at(first),
			None => syntaxes,
		};
		if syntaxes.is_empty() {
			return Err(Fail::NoMatch);
		}

		for syntax in Syntax::PARSE_ORDER {
			if !syntaxes.contains(syntax) || self.hints.rules_out(syntax) {
				continue;
			}
			if let Some(parsed) = input.attempt(|input| syntax::parse(syntax, self, input))? {
				return Ok(parsed);
			}
		}
		Err(Fail::NoMatch)
	}

	/// Whether any allowed syntax could begin at `input`; see [`Syntax::starts_at`].
	#[must_use]
	pub fn starts_syntax(&self, input: &Input) -> bool {
		let Some(&first) = input.as_bytes().first() else {
			return false;
		};
		(self.syntaxes & Syntax::starting_with(first))
			.iter()
			.any(|syntax| syntax.starts_at(input))
	}

	/// Whether `input` ends this scope or one enclosing it, so that nothing in this scope may
	/// consume it.
	///
	/// The opener of a matched pair counts: the parent has to see the pair to skip it, rather than
	/// a child consuming its opening token.
	#[must_use]
	pub fn at_terminal(&self, input: &Input) -> bool {
		// every terminal and pair opener begins with a boundary byte, but for the end of the input
		if input
			.as_bytes()
			.first()
			.is_some_and(|&byte| !Scope::is_boundary_byte(byte))
		{
			return false;
		}

		let opens_pair = (self.scopes() & MATCHED_PAIR_SCOPES)
			.iter()
			.filter_map(|scope| scope.bracket_delimiters())
			.any(|(open, _)| input.as_bytes().first() == Some(&open));

		opens_pair
			|| self.scope.ends_at(input)
			|| self
				.parents
				.iter()
				.any(|scope| scope.ends_everything_at(input))
	}

	/// Consume a balanced bracket pair of an enclosing [`MATCHED_PAIR_SCOPES`] scope whole, as
	/// text, so that the brackets inside it cannot end that scope.
	///
	/// # Errors
	/// If no such pair begins the input.
	pub fn matched_pairs<'data>(&self, input: &mut Input<'data>) -> PResult<&'data str> {
		for scope in (self.scopes() & MATCHED_PAIR_SCOPES).iter() {
			let Some((open, close)) = scope.bracket_delimiters() else {
				continue;
			};
			if input.as_bytes().first() != Some(&open) {
				continue;
			}
			let len = match &self.bracket_pairs {
				Some(pairs) => pairs.borrow_mut().span(input, open, close),
				None => balanced_span(input.as_bytes(), open, close),
			};
			if let Some(len) = len {
				return Ok(input.advance(len));
			}
		}
		Err(Fail::NoMatch)
	}

	/// Consume the line prefix required at the start of each line in this context, e.g. `> `
	/// inside a quote. Consumes nothing when there is no enclosing container, so it can be applied
	/// unconditionally at the start of every line.
	///
	/// # Errors
	/// If the line does not begin with the prefix.
	pub fn line_prefix<'data>(&self, input: &mut Input<'data>) -> PResult<&'data str> {
		self.scopes()
			.iter()
			.find(|scope| scope.has_line_prefix())
			.unwrap_or(Scope::None)
			.line_prefix(input)
	}

	/// The current scope and every scope enclosing it.
	#[must_use]
	pub fn scopes(&self) -> ScopeSet {
		self.parents | self.scope
	}
}

impl Default for Context {
	fn default() -> Self {
		Self::new(Options::default())
	}
}

#[cfg(test)]
mod test {
	use super::{Context, DEFAULT_FUEL, Options};
	use crate::scope::Scope;
	use crate::syntax::{Syntax, SyntaxSet};

	/// The syntax bits fill everything below [`Options::DEV_LINKS`], and the flags round trip.
	#[test]
	fn flags_layout() {
		assert_eq!(
			SyntaxSet::all().as_u32() | Options::DEV_LINKS,
			Options::ALL_FLAGS
		);
		assert_eq!(Options::default().flags(), Options::ALL_FLAGS);

		let options = Options::from_flags(Syntax::LINKS.as_u32(), 7);
		assert_eq!(options.syntaxes, Syntax::LINKS);
		assert!(!options.dev_links);
		assert_eq!(options.fuel, 7);

		// bits no syntax uses are ignored, so every bit set allows everything
		let everything = Options::from_flags(u32::MAX, DEFAULT_FUEL);
		assert_eq!(everything.flags(), Options::ALL_FLAGS);

		// and so does no bit set, since no syntax at all would be plain text
		for flags in [0, 1 << 31] {
			let zero = Options::from_flags(flags, DEFAULT_FUEL);
			assert_eq!(zero.flags(), Options::ALL_FLAGS, "flags {flags:#x}");
		}
	}

	/// The pairs matched for a whole source are the ones [`balanced_span`] finds from each offset
	/// of it, for every string of brackets up to a length and a few longer ones.
	#[test]
	fn bracket_pairs_agree_with_balanced_span() {
		use super::{BracketPairs, balanced_span};
		use crate::Input;

		let mut sources = vec![
			"a [b [c] d] e] f [g".to_owned(),
			"[é[\n]]é[".to_owned(),
			"]]][[[]".to_owned(),
		];
		for len in 0..=10u32 {
			for bits in 0..1u32 << len {
				sources.push(
					(0..len)
						.map(|bit| if bits >> bit & 1 == 0 { '[' } else { ']' })
						.collect(),
				);
			}
		}

		for source in &sources {
			let mut pairs = BracketPairs::default();
			let mut input = Input::from(source.as_str());
			while !input.is_empty() {
				assert_eq!(
					pairs.span(&input, b'[', b']'),
					balanced_span(input.as_bytes(), b'[', b']'),
					"{source:?} at {}",
					input.start
				);
				input.any_char().expect("the input is not empty");
			}
		}
	}

	/// One [`BracketPairs`] read against a second source matches that source's pairs, not the
	/// first's.
	#[test]
	fn bracket_pairs_follow_the_source() {
		use super::BracketPairs;
		use crate::Input;

		let mut pairs = BracketPairs::default();
		assert_eq!(pairs.span(&Input::from("[a]"), b'[', b']'), Some(3));
		assert_eq!(pairs.span(&Input::from("[ab"), b'[', b']'), None);
		assert_eq!(pairs.span(&Input::from("[[]]"), b'[', b']'), Some(4));
	}

	/// The contexts of one parse share one reading of the source's bracket pairs, and a context
	/// that reads other text does not.
	#[test]
	fn bracket_pairs_are_shared_within_a_parse() {
		use std::rc::Rc;

		let context = Context::default();
		assert!(context.bracket_pairs.is_none());

		let outer = context.with_bracket_pairs();
		let inner = outer
			.clone()
			.with_scope(Scope::MaskedLinkText)
			.with_bracket_pairs();
		let (Some(outer_pairs), Some(inner_pairs)) = (&outer.bracket_pairs, &inner.bracket_pairs)
		else {
			panic!("no pairs to share");
		};
		assert!(Rc::ptr_eq(outer_pairs, inner_pairs));
		assert!(outer.fresh().bracket_pairs.is_none());
	}

	/// Fuel is one tank for the whole parse: every context derived from the same [`Context::new`]
	/// draws from it, so nesting cannot mint more.
	#[test]
	fn derived_contexts_share_one_tank() {
		let context = Context::new(Options {
			fuel: 4,
			..Default::default()
		});

		let child = context.clone().with_scope(Scope::Quote);
		let grandchild = child.clone().with_deeper_list();
		// `fresh` resets scope state, but deliberately not the budget.
		let unrelated = grandchild.fresh();

		for ctx in [&context, &child, &grandchild, &unrelated] {
			assert!(ctx.remaining_fuel().consume());
			assert_eq!(context.remaining_fuel(), ctx.remaining_fuel());
		}

		assert_eq!(*context.remaining_fuel(), 0);
		// The fourth draw emptied the tank; every context now reports empty rather than one of
		// them still holding a reserve.
		for ctx in [&context, &child, &grandchild, &unrelated] {
			assert!(!ctx.remaining_fuel().consume());
		}
	}
}
