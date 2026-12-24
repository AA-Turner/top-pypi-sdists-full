//! The URL a Discord Markdown link carries: an [`Href`], the string the WHATWG URL parser
//! serializes it to.
//!
//! Links only ever need that string, and the URL parser costs thousands of instructions a URL to
//! produce it. Nearly every link is an `http` or `https` URL that the parser would copy as it is
//! written, so [`PlainUrl`] reads those in one pass over their bytes and leaves the rest to
//! [`url::Url`].

#![warn(clippy::pedantic)]

mod plain;

use std::{fmt, str::FromStr};

use url::Url;

pub use plain::PlainUrl;

/// A URL, as the URL parser serializes it.
///
/// Every `Href` is the serialization of a [`Url`]: one comes from a [`Url`], or from a
/// [`PlainUrl`], which is only ever a URL the parser serializes as the same string.
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct Href(Box<str>);

impl Href {
	/// The URL's serialization.
	#[must_use]
	pub fn as_str(&self) -> &str {
		&self.0
	}

	/// Parse this URL.
	///
	/// # Panics
	/// Never: an `Href` is a URL's serialization, which parses back to the same URL.
	#[must_use]
	pub fn to_url(&self) -> Url {
		Url::parse(&self.0).expect("an href is a serialized URL")
	}
}

impl From<Url> for Href {
	fn from(url: Url) -> Self {
		Self(String::from(url).into_boxed_str())
	}
}

/// Parsed as a [`Url`], and serialized as the parser serializes it.
impl FromStr for Href {
	type Err = url::ParseError;

	fn from_str(text: &str) -> Result<Self, Self::Err> {
		Url::parse(text).map(Self::from)
	}
}

impl From<&Href> for Url {
	fn from(href: &Href) -> Self {
		href.to_url()
	}
}

impl AsRef<str> for Href {
	fn as_ref(&self) -> &str {
		self.as_str()
	}
}

impl fmt::Display for Href {
	fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
		f.write_str(&self.0)
	}
}

impl PartialEq<str> for Href {
	fn eq(&self, other: &str) -> bool {
		self.as_str() == other
	}
}

impl PartialEq<&str> for Href {
	fn eq(&self, other: &&str) -> bool {
		self.as_str() == *other
	}
}

#[cfg(feature = "serde")]
impl serde::Serialize for Href {
	fn serialize<S: serde::Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
		serializer.serialize_str(&self.0)
	}
}

/// Deserialized by parsing, as a [`Url`] is, so that an `Href` is always a URL's serialization.
#[cfg(feature = "serde")]
impl<'de> serde::Deserialize<'de> for Href {
	fn deserialize<D: serde::Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
		let text = <std::borrow::Cow<'de, str>>::deserialize(deserializer)?;
		Url::parse(&text)
			.map(Self::from)
			.map_err(serde::de::Error::custom)
	}
}

#[cfg(test)]
mod test {
	use url::Url;

	use super::Href;

	#[test]
	fn is_the_serialization_of_its_url() {
		let url = Url::parse("HTTPS://Example.COM:443/a/../b?c#d").unwrap();
		let href = Href::from(url.clone());
		assert_eq!(href, "https://example.com/b?c#d");
		assert_eq!(href.to_url(), url);
		assert_eq!(href.to_string(), url.as_str());
	}
}
