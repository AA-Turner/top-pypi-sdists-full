use crate::{node::Inline, span::Span};

/// Iterator over inline nodes.
///
/// Created by [`Inline::iter`].
pub struct Iter<'data, 'node, S>
where
	S: Span,
{
	node: Option<&'node Inline<'data, S>>,
	children: Option<Box<dyn Iterator<Item = &'node Inline<'data, S>> + 'node>>,
}

impl<'data, S> Inline<'data, S>
where
	S: Span,
{
	/// Returns an iterator over this node and all child nodes, at every depth.
	///
	/// Depth matters to [`Self::content`]: a modifier's own [`Self::text`] is
	/// [`None`], so stopping at the direct children made `**_text_**` look textless.
	#[must_use]
	pub fn iter<'node>(&'node self) -> Iter<'data, 'node, S> {
		Iter {
			node: Some(self),
			// TODO: it's a bit awkward to re-box after this technically returns a pre-boxed iterator
			children: Some(Box::new(self.children().flat_map(Inline::iter))),
		}
	}
}

impl<'data, 'node, S: Span> IntoIterator for &'node Inline<'data, S> {
	type Item = &'node Inline<'data, S>;
	type IntoIter = Iter<'data, 'node, S>;

	fn into_iter(self) -> Self::IntoIter {
		self.iter()
	}
}

impl<'data, 'node, S> std::iter::Iterator for Iter<'data, 'node, S>
where
	S: Span,
{
	type Item = &'node Inline<'data, S>;

	fn next(&mut self) -> Option<Self::Item> {
		if let Some(node) = self.node.take() {
			Some(node)
		} else if let Some(children) = &mut self.children {
			children.next()
		} else {
			None
		}
	}
}
