//! Forward/backward request bodies built from span arrays, and their uploads.
//!
//! The wire contract is the Python client's: `body` produces the bytes
//! `_ForwardBackwardPiece.serialize` produces for the same datums and
//! settings, and `upload` sends them as `Session._maybe_upload_request`
//! does. No server change.

pub mod body;
pub mod datum;
pub mod nested;
pub mod upload;

use std::fmt;

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Error {
    /// The datums or settings are not a valid request (Python: ValueError).
    Invalid(String),
    /// Reading or encoding the datums failed (Python: build it in Python).
    Build(String),
    /// A call failed with a gRPC status (Python: RiverConnectionError).
    Connection {
        code: &'static str,
        details: String,
        context: String,
    },
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Error::Invalid(message) | Error::Build(message) => f.write_str(message),
            Error::Connection {
                code,
                details,
                context,
            } => write!(f, "{context} failed: {code}: {details}"),
        }
    }
}

impl std::error::Error for Error {}
