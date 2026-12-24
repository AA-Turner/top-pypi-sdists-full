use crate::fuel::OutOfFuel;

/// Why a parser did not produce anything.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Fail {
	/// The input is not what this parser reads. Another alternative may be tried in its place.
	NoMatch,
	/// The parse exhausted its fuel. This ends the whole parse: no alternative may be tried, or the
	/// budget would not bound anything.
	OutOfFuel,
}

impl From<OutOfFuel> for Fail {
	#[inline]
	fn from(OutOfFuel: OutOfFuel) -> Self {
		Self::OutOfFuel
	}
}

/// The result of a parser.
pub type PResult<T> = Result<T, Fail>;
