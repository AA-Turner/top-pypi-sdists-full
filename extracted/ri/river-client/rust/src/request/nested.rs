//! The Nested encoding of a dict of arrays, laid out before it is filled.
//!
//! This is the subset of `river_client._nested_codec` a training datum uses:
//! a dict of string keys to numeric arrays. A datum's layout (every array's
//! header and data position) depends only on its keys, dtypes and shapes, so
//! the encoder sizes the payload first, reads each array straight into its
//! place, and writes each header's checksum last. Alignment padding is
//! relative to the payload's start, as in a standalone payload.

use xxhash_rust::xxh64::xxh64;

const HEADER: [u8; 8] = *b"NEST\x01\x00\x00\x00";
const CHECKSUM_SEED: u64 = 0x4E45_5354;
const TAG_ARRAY: u8 = 0;
const TAG_DICT: u8 = 1;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum DType {
    I32,
    I64,
    U8,
    F32,
}

impl DType {
    fn code(self) -> u8 {
        match self {
            DType::I32 => 3,
            DType::I64 => 4,
            DType::U8 => 5,
            DType::F32 => 9,
        }
    }

    pub fn size(self) -> usize {
        match self {
            DType::U8 => 1,
            DType::I32 | DType::F32 => 4,
            DType::I64 => 8,
        }
    }
}

fn align8(position: usize) -> usize {
    (position + 7) & !7
}

/// One array's place in the payload.
#[derive(Clone, Debug)]
pub struct Entry {
    pub key: String,
    pub dtype: DType,
    pub shape: Vec<u64>,
    /// Where its `TAG_ARRAY` byte is.
    header: usize,
    /// Where its data starts, and its length in bytes.
    pub data: usize,
    pub nbytes: usize,
}

impl Entry {
    pub fn range(&self) -> std::ops::Range<usize> {
        self.data..self.data + self.nbytes
    }
}

/// A dict's layout: its entries in key order and the payload's size.
#[derive(Clone, Debug)]
pub struct Layout {
    pub entries: Vec<Entry>,
    pub size: usize,
}

impl Layout {
    /// Lays out `fields` (key, dtype, shape) in order. A zero-dimensional
    /// array is written as one element of shape `[1]`, as the Python codec
    /// writes scalars; datums have none.
    pub fn new(fields: &[(&str, DType, &[u64])]) -> Self {
        let mut position = HEADER.len() + 1 + 4;
        let mut entries = Vec::with_capacity(fields.len());
        for &(key, dtype, shape) in fields {
            position += 2 + key.len();
            let header = position;
            position = align8(position + 3 + 8 * shape.len() + 8);
            let count: u64 = shape.iter().product();
            let nbytes = count as usize * dtype.size();
            entries.push(Entry {
                key: key.to_owned(),
                dtype,
                shape: shape.to_vec(),
                header,
                data: position,
                nbytes,
            });
            position += nbytes;
        }
        Layout {
            entries,
            size: position,
        }
    }

    pub fn entry(&self, key: &str) -> Option<&Entry> {
        self.entries.iter().find(|entry| entry.key == key)
    }

    /// Writes everything but the arrays' data and checksums into `out`
    /// (`self.size` bytes), zeroing alignment padding.
    pub fn write_frame(&self, out: &mut [u8]) {
        assert_eq!(out.len(), self.size);
        out[..HEADER.len()].copy_from_slice(&HEADER);
        let mut position = HEADER.len();
        out[position] = TAG_DICT;
        out[position + 1..position + 5].copy_from_slice(&(self.entries.len() as u32).to_le_bytes());
        position += 5;
        for entry in &self.entries {
            out[position..position + 2].copy_from_slice(&(entry.key.len() as u16).to_le_bytes());
            position += 2;
            out[position..position + entry.key.len()].copy_from_slice(entry.key.as_bytes());
            position += entry.key.len();
            debug_assert_eq!(position, entry.header);
            out[position] = TAG_ARRAY;
            out[position + 1] = entry.dtype.code();
            out[position + 2] = entry.shape.len() as u8;
            position += 3;
            for &dimension in &entry.shape {
                out[position..position + 8].copy_from_slice(&dimension.to_le_bytes());
                position += 8;
            }
            // The checksum's place; `seal` fills it.
            position += 8;
            out[position..entry.data].fill(0);
            position = entry.data + entry.nbytes;
        }
    }

    /// Writes each array's checksum, once its data is in place.
    pub fn seal(&self, out: &mut [u8]) {
        for entry in &self.entries {
            let checksum = xxh64(&out[entry.range()], CHECKSUM_SEED);
            let at = entry.header + 3 + 8 * entry.shape.len();
            out[at..at + 8].copy_from_slice(&checksum.to_le_bytes());
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn encodes_what_the_python_codec_does() {
        let layout = Layout::new(&[
            ("ids", DType::I64, &[3]),
            ("weights", DType::F32, &[2, 2]),
            ("handle", DType::U8, &[5]),
            ("top", DType::I32, &[1, 3]),
        ]);
        let mut out = vec![0xAA; layout.size];
        layout.write_frame(&mut out);
        let fill = |out: &mut [u8], key: &str, bytes: Vec<u8>| {
            let range = layout.entry(key).unwrap().range();
            out[range].copy_from_slice(&bytes);
        };
        fill(
            &mut out,
            "ids",
            [1i64, -2, 3].iter().flat_map(|v| v.to_le_bytes()).collect(),
        );
        fill(
            &mut out,
            "weights",
            [0.5f32, 1.5, -2.0, 0.0]
                .iter()
                .flat_map(|v| v.to_le_bytes())
                .collect(),
        );
        fill(&mut out, "handle", b"abcde".to_vec());
        fill(
            &mut out,
            "top",
            [7i32, 8, 9].iter().flat_map(|v| v.to_le_bytes()).collect(),
        );
        layout.seal(&mut out);

        // `river_client._nested_codec.to_bytes` of the same dict:
        // {"ids": int64 [1, -2, 3], "weights": float32 [[0.5, 1.5], [-2, 0]],
        //   "handle": uint8 b"abcde", "top": int32 [[7, 8, 9]]}.
        let python = [
            "4e45535401000000010400000003006964730004010300000000000000b0056f",
            "3157641f970000000100000000000000feffffffffffffff0300000000000000",
            "07007765696768747300090202000000000000000200000000000000b4d92bf1",
            "7df97d98000000000000003f0000c03f000000c000000000060068616e646c65",
            "0005010500000000000000a66f5a2cf4ad17be00000000006162636465030074",
            "6f7000030201000000000000000300000000000000d35d80bb72a13ce2000000",
            "070000000800000009000000",
        ]
        .concat();
        let python: Vec<u8> = (0..python.len())
            .step_by(2)
            .map(|i| u8::from_str_radix(&python[i..i + 2], 16).unwrap())
            .collect();
        assert_eq!(out, python);
    }

    #[test]
    fn empty_arrays_are_aligned_like_python() {
        // Python: header 8, dict 5, key 2+1, array 3+8+8 -> 35, aligned 40.
        let layout = Layout::new(&[("x", DType::U8, &[0])]);
        assert_eq!(layout.entries[0].data, 40);
        assert_eq!(layout.size, 40);
    }
}
