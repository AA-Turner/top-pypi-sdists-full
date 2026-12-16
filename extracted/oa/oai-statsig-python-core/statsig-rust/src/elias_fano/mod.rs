//! Exact, packed sets of 48-bit ranks.
use std::io;
mod buckets;
mod builder;
pub(crate) mod packed;
mod sort;
pub(crate) use builder::{BuildError, Builder, PreparedSet};
pub(crate) const COUNT_BYTES: usize = size_of::<u64>();
#[cfg(test)]
mod tests;

fn invalid(message: &str) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidData, message)
}
fn read_u32(bytes: &[u8], offset: usize) -> u32 {
    u32::from_le_bytes(bytes[offset..offset + 4].try_into().unwrap())
}
fn read_u64(bytes: &[u8], offset: usize) -> u64 {
    u64::from_le_bytes(bytes[offset..offset + 8].try_into().unwrap())
}
fn checked_add(a: usize, b: usize) -> io::Result<usize> {
    a.checked_add(b)
        .ok_or_else(|| invalid("EF offset overflow"))
}
fn checked_mul(a: usize, b: usize) -> io::Result<usize> {
    a.checked_mul(b)
        .ok_or_else(|| invalid("EF offset overflow"))
}
