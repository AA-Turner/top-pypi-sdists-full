//! The Python bindings of `river_client._ext`, river-client's only compiled
//! module, one submodule per part of the crate:
//!
//! - `rollout`: the sampling runtime behind `RolloutEngine(..., core="rust")`.
//! - `store`: the RL trainer's checkpoint store (river_client/rl/store.py).
//! - `request`: backward requests built and uploaded off the GIL
//!   (river_client/_native_request.py).
//!
//! It ships in the same wheel as the Python code that calls it, so the two
//! never come from different releases; `PROTOCOL` only catches an editable
//! checkout whose extension was built from older sources.

mod request;
mod rollout;
mod store;

use pyo3::prelude::*;

/// Bump with any change to a submodule's classes, functions or constants
/// that river-client's Python code depends on (river_client/_extension.py).
const PROTOCOL: u32 = 5;

#[pymodule]
fn _ext(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add("PROTOCOL", PROTOCOL)?;
    let rollout = PyModule::new(module.py(), "rollout")?;
    rollout::register(&rollout)?;
    module.add_submodule(&rollout)?;
    let store = PyModule::new(module.py(), "store")?;
    store::register(&store)?;
    module.add_submodule(&store)?;
    let request = PyModule::new(module.py(), "request")?;
    request::register(&request)?;
    module.add_submodule(&request)?;
    Ok(())
}
