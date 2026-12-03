//! File names of checkpoint files.

use super::error::Error;

/// The name of the file whose id is `name`.
pub fn segment_file(name: &str) -> String {
    format!("trainer-segment-{name}.bin")
}

/// File ids are 32 lowercase hex digits (`uuid4().hex`).
pub fn check_name(name: &str) -> Result<(), Error> {
    if name.len() == 32
        && name
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
    {
        Ok(())
    } else {
        Err(Error::invalid("invalid checkpoint file name"))
    }
}
