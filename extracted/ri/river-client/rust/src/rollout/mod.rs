//! The sampling runtime behind the Rust rollout core
//! (`RolloutEngine(..., core="rust")`), bound in `river_client._ext.rollout`.

pub mod collect;
pub mod config;
pub mod core;
pub mod push;
pub mod state;
pub mod submit;
pub mod transport;
pub mod wire;
