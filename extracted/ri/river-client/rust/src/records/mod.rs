//! The RL trainer's checkpoint storage (storage version 8), behind
//! `river_client.rl.store`.
//!
//! A checkpoint is immutable blobs in append-only files named
//! `trainer-segment-<32 hex>.bin`, plus an index of references to them; see
//! [`v8`] and `python/river-client/docs/design-rl-state-store.md`. Reads go
//! through [`Reader`], which runs many positional reads at once.

pub mod error;
pub mod reader;
pub mod refs;
pub mod v8;

pub use error::Error;
pub use reader::{Read, Reader};
pub use refs::{check_name, segment_file};
