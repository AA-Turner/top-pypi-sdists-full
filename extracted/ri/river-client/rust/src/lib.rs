//! river-client's native code, built into the package as `river_client._ext`.
//!
//! - [`rollout`]: the sampling runtime behind `RolloutEngine(..., core="rust")`.
//! - [`records`]: the RL trainer's checkpoint storage (`river_client.rl.store`).
//! - [`request`]: backward request bodies built from checkpoint files and
//!   uploaded in chunks (`river_client._native_request`).
//!
//! The Python bindings are behind the `python` feature, which the wheel build
//! enables; without it this is a plain Rust library, so its tests need no
//! Python interpreter.

pub mod records;
pub mod request;
pub mod rollout;

#[cfg(feature = "python")]
mod python;

#[allow(clippy::all, clippy::pedantic, missing_docs)]
pub mod pb {
    pub mod river {
        pub mod sampling {
            pub mod v1 {
                include!(concat!(env!("OUT_DIR"), "/river.sampling.v1.rs"));
            }
        }
        pub mod api {
            pub mod v1 {
                include!(concat!(env!("OUT_DIR"), "/river.api.v1.rs"));
            }
        }
    }
}
