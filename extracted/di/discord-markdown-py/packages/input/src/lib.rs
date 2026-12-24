//! What the Discord Markdown parser is written with: the [`Input`] cursor a parser consumes from,
//! the [`Fail`] it gives up with, and the [`fuel`] that bounds how much work a parse may do.
//!
//! Nothing here knows any Markdown. The grammar lives in `discord-markdown`, which re-exports all
//! of this.

#![warn(clippy::pedantic)]

mod fail;
pub mod fuel;
mod input;

pub use fail::{Fail, PResult};
pub use input::{Input, source_index::SourceIndex};
