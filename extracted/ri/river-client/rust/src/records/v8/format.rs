//! Storage version 8's binary records: rollout heads, the index, and the
//! manifest line that names the index.
//!
//! All integers are little-endian. A file id is 16 bytes on disk and 32 hex
//! digits as a name. Every record starts with a 4-byte magic and is checked
//! with xxh3-64 by whoever names it (the index names heads, the manifest
//! names the index).

use crate::records::error::Error;
use xxhash_rust::xxh3::xxh3_64;

pub const HEAD_MAGIC: &[u8; 4] = b"RH8\0";
pub const INDEX_MAGIC: &[u8; 4] = b"RI8\0";

/// A reference by file index: (file, offset, length).
pub type Ref = (u32, u64, u64);

pub fn hash(bytes: &[u8]) -> u64 {
    xxh3_64(bytes)
}

/// A file id's 16 bytes from its 32-hex-digit name.
pub fn name_bytes(name: &str) -> Result<[u8; 16], Error> {
    crate::records::refs::check_name(name)?;
    let mut out = [0u8; 16];
    for (i, chunk) in name.as_bytes().chunks(2).enumerate() {
        let digit = |c: u8| match c {
            b'0'..=b'9' => c - b'0',
            _ => c - b'a' + 10,
        };
        out[i] = digit(chunk[0]) << 4 | digit(chunk[1]);
    }
    Ok(out)
}

pub fn name_from_bytes(bytes: &[u8]) -> String {
    const HEX: &[u8; 16] = b"0123456789abcdef";
    let mut out = String::with_capacity(32);
    for b in bytes {
        out.push(HEX[(b >> 4) as usize] as char);
        out.push(HEX[(b & 15) as usize] as char);
    }
    out
}

/// A fresh file id.
pub fn new_name() -> String {
    uuid::Uuid::new_v4().simple().to_string()
}

struct Out(Vec<u8>);

impl Out {
    fn u8(&mut self, v: u8) {
        self.0.push(v);
    }
    fn u16(&mut self, v: u16) {
        self.0.extend_from_slice(&v.to_le_bytes());
    }
    fn u32(&mut self, v: u32) {
        self.0.extend_from_slice(&v.to_le_bytes());
    }
    fn u64(&mut self, v: u64) {
        self.0.extend_from_slice(&v.to_le_bytes());
    }
    fn bytes(&mut self, v: &[u8]) {
        self.0.extend_from_slice(v);
    }
    fn len_u32(&mut self, n: usize) -> Result<(), Error> {
        self.u32(u32::try_from(n).map_err(|_| Error::invalid("checkpoint record too large"))?);
        Ok(())
    }
    fn short(&mut self, v: &[u8]) -> Result<(), Error> {
        self.u16(u16::try_from(v.len()).map_err(|_| Error::invalid("checkpoint id too long"))?);
        self.bytes(v);
        Ok(())
    }
}

struct In<'a> {
    bytes: &'a [u8],
    at: usize,
}

impl<'a> In<'a> {
    fn take(&mut self, n: usize) -> Result<&'a [u8], Error> {
        let end = self
            .at
            .checked_add(n)
            .filter(|&end| end <= self.bytes.len())
            .ok_or_else(|| Error::invalid("truncated checkpoint record"))?;
        let out = &self.bytes[self.at..end];
        self.at = end;
        Ok(out)
    }
    fn u8(&mut self) -> Result<u8, Error> {
        Ok(self.take(1)?[0])
    }
    fn u16(&mut self) -> Result<u16, Error> {
        Ok(u16::from_le_bytes(self.take(2)?.try_into().unwrap()))
    }
    fn u32(&mut self) -> Result<u32, Error> {
        Ok(u32::from_le_bytes(self.take(4)?.try_into().unwrap()))
    }
    fn u64(&mut self) -> Result<u64, Error> {
        Ok(u64::from_le_bytes(self.take(8)?.try_into().unwrap()))
    }
    fn short(&mut self) -> Result<&'a [u8], Error> {
        let n = self.u16()? as usize;
        self.take(n)
    }
    fn string(&mut self) -> Result<String, Error> {
        String::from_utf8(self.short()?.to_vec())
            .map_err(|_| Error::invalid("invalid checkpoint id"))
    }
    fn done(&self) -> Result<(), Error> {
        if self.at == self.bytes.len() {
            Ok(())
        } else {
            Err(Error::invalid("trailing bytes in checkpoint record"))
        }
    }
}

/// A rollout head with references by name-table position.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Head {
    /// The file ids the head reaches, deduplicated, in first-use order; the
    /// references below index into it.
    pub files: Vec<String>,
    pub fields: Vec<u8>,
    pub spans: Vec<Ref>,
    pub messages: Vec<Ref>,
    /// SHA-256 digests of the images the rollout names, sorted: the image
    /// store keeps them while the head is committed.
    pub images: Vec<Digest>,
}

/// An image's SHA-256.
pub type Digest = [u8; 32];

pub fn digest_from_hex(hex: &str) -> Result<Digest, Error> {
    let bytes = hex.as_bytes();
    if bytes.len() != 64
        || !bytes
            .iter()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(b))
    {
        return Err(Error::invalid("invalid image digest"));
    }
    let mut out = [0u8; 32];
    for (i, pair) in bytes.chunks(2).enumerate() {
        let digit = |c: u8| match c {
            b'0'..=b'9' => c - b'0',
            _ => c - b'a' + 10,
        };
        out[i] = digit(pair[0]) << 4 | digit(pair[1]);
    }
    Ok(out)
}

pub fn digest_hex(digest: &Digest) -> String {
    name_from_bytes(digest)
}

fn put_digests(out: &mut Out, digests: &[Digest]) -> Result<(), Error> {
    out.len_u32(digests.len())?;
    for d in digests {
        out.bytes(d);
    }
    Ok(())
}

fn get_digests(input: &mut In) -> Result<Vec<Digest>, Error> {
    let n = input.u32()? as usize;
    if n.saturating_mul(32) > input.bytes.len() - input.at {
        return Err(Error::invalid("truncated checkpoint record"));
    }
    (0..n)
        .map(|_| Ok(input.take(32)?.try_into().unwrap()))
        .collect()
}

fn put_refs(out: &mut Out, refs: &[Ref]) -> Result<(), Error> {
    out.len_u32(refs.len())?;
    for &(file, offset, len) in refs {
        out.u32(file);
        out.u64(offset);
        out.u64(len);
    }
    Ok(())
}

fn get_refs(input: &mut In, files: usize) -> Result<Vec<Ref>, Error> {
    let n = input.u32()? as usize;
    // Each row is 20 bytes; refuse counts the record cannot hold before
    // allocating for them.
    if n.saturating_mul(20) > input.bytes.len() - input.at {
        return Err(Error::invalid("truncated checkpoint record"));
    }
    let mut out = Vec::with_capacity(n);
    for _ in 0..n {
        let file = input.u32()?;
        if file as usize >= files {
            return Err(Error::invalid("invalid checkpoint reference"));
        }
        out.push((file, input.u64()?, input.u64()?));
    }
    Ok(out)
}

fn put_names(out: &mut Out, names: &[String]) -> Result<(), Error> {
    out.len_u32(names.len())?;
    for name in names {
        out.bytes(&name_bytes(name)?);
    }
    Ok(())
}

fn get_names(input: &mut In) -> Result<Vec<String>, Error> {
    let n = input.u32()? as usize;
    if n.saturating_mul(16) > input.bytes.len() - input.at {
        return Err(Error::invalid("truncated checkpoint record"));
    }
    (0..n)
        .map(|_| Ok(name_from_bytes(input.take(16)?)))
        .collect()
}

impl Head {
    pub fn encode(&self) -> Result<Vec<u8>, Error> {
        let mut out = Out(Vec::with_capacity(
            32 + self.files.len() * 16
                + self.fields.len()
                + (self.spans.len() + self.messages.len()) * 20,
        ));
        out.bytes(HEAD_MAGIC);
        put_names(&mut out, &self.files)?;
        out.len_u32(self.fields.len())?;
        out.bytes(&self.fields);
        put_refs(&mut out, &self.spans)?;
        put_refs(&mut out, &self.messages)?;
        put_digests(&mut out, &self.images)?;
        Ok(out.0)
    }

    pub fn decode(bytes: &[u8]) -> Result<Head, Error> {
        let mut input = In { bytes, at: 0 };
        if input.take(4)? != HEAD_MAGIC {
            return Err(Error::invalid("not a checkpoint head"));
        }
        let files = get_names(&mut input)?;
        let n = input.u32()? as usize;
        let fields = input.take(n)?.to_vec();
        let spans = get_refs(&mut input, files.len())?;
        let messages = get_refs(&mut input, files.len())?;
        let images = get_digests(&mut input)?;
        input.done()?;
        Ok(Head {
            files,
            fields,
            spans,
            messages,
            images,
        })
    }
}

/// A committed head's entry in the index.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct HeadEntry {
    pub id: String,
    pub key: Option<String>,
    /// Where the head record is, by index file-table position.
    pub at: Ref,
    pub hash: u64,
}

/// The committed index: every file a commit names with its committed
/// length, the heads, and the references the run state names outside them.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Index {
    pub files: Vec<(String, u64)>,
    pub heads: Vec<HeadEntry>,
    pub state_refs: Vec<Ref>,
    /// Images the run state names outside heads.
    pub state_images: Vec<Digest>,
}

impl Index {
    pub fn encode(&self) -> Result<Vec<u8>, Error> {
        let mut out = Out(Vec::with_capacity(
            16 + self.files.len() * 24 + self.heads.len() * 80 + self.state_refs.len() * 20,
        ));
        out.bytes(INDEX_MAGIC);
        out.len_u32(self.files.len())?;
        for (name, committed) in &self.files {
            out.bytes(&name_bytes(name)?);
            out.u64(*committed);
        }
        out.len_u32(self.heads.len())?;
        for head in &self.heads {
            out.short(head.id.as_bytes())?;
            match &head.key {
                None => out.u8(0),
                Some(key) => {
                    out.u8(1);
                    out.short(key.as_bytes())?;
                }
            }
            out.u32(head.at.0);
            out.u64(head.at.1);
            out.u64(head.at.2);
            out.u64(head.hash);
        }
        put_refs(&mut out, &self.state_refs)?;
        put_digests(&mut out, &self.state_images)?;
        Ok(out.0)
    }

    pub fn decode(bytes: &[u8]) -> Result<Index, Error> {
        let mut input = In { bytes, at: 0 };
        if input.take(4)? != INDEX_MAGIC {
            return Err(Error::invalid("not a checkpoint index"));
        }
        let n = input.u32()? as usize;
        if n.saturating_mul(24) > bytes.len() {
            return Err(Error::invalid("truncated checkpoint record"));
        }
        let mut files = Vec::with_capacity(n);
        for _ in 0..n {
            let name = name_from_bytes(input.take(16)?);
            files.push((name, input.u64()?));
        }
        let n = input.u32()? as usize;
        let mut heads = Vec::with_capacity(n.min(bytes.len() / 32));
        for _ in 0..n {
            let id = input.string()?;
            let key = match input.u8()? {
                0 => None,
                1 => Some(input.string()?),
                _ => return Err(Error::invalid("invalid checkpoint index")),
            };
            let file = input.u32()?;
            if file as usize >= files.len() {
                return Err(Error::invalid("invalid checkpoint reference"));
            }
            let at = (file, input.u64()?, input.u64()?);
            heads.push(HeadEntry {
                id,
                key,
                at,
                hash: input.u64()?,
            });
        }
        let state_refs = get_refs(&mut input, files.len())?;
        let state_images = get_digests(&mut input)?;
        input.done()?;
        Ok(Index {
            files,
            heads,
            state_refs,
            state_images,
        })
    }
}

/// The manifest's storage line: the index's file, offset, length and hash.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct IndexRef {
    pub name: String,
    pub offset: u64,
    pub len: u64,
    pub hash: u64,
}

const MANIFEST_PREFIX: &str = r#"{"__river_arrays__":{"version":"#;

/// Refuse a run state that is not a JSON object or holds the storage key.
pub fn check_state(state: &[u8]) -> Result<(), Error> {
    object_body(state)?;
    if members(state)?.iter().any(|(_, key)| key == STORAGE_KEY) {
        return Err(Error::invalid(
            "the run state must not hold __river_arrays__",
        ));
    }
    Ok(())
}

/// The manifest: the caller's run state (a JSON object, verbatim) with the
/// storage entry `"__river_arrays__"` first among its keys, as earlier
/// storage versions kept it among theirs: readers of the run state read
/// `trainer.json` as they did.
pub fn manifest(index: &IndexRef, state: &[u8]) -> Result<Vec<u8>, Error> {
    let body = object_body(state)?;
    let storage = format!(
        r#"{MANIFEST_PREFIX}8,"index":["{}",{},{},"{:016x}"]}}"#,
        index.name, index.offset, index.len, index.hash
    );
    let mut out = Vec::with_capacity(storage.len() + state.len() + 3);
    out.extend_from_slice(storage.as_bytes());
    if !body.is_empty() {
        out.push(b',');
        out.extend_from_slice(body);
    }
    out.extend_from_slice(b"}\n");
    Ok(out)
}

/// The members of a JSON object's text, without its braces (empty for
/// `{}`).
pub(crate) fn object_body(state: &[u8]) -> Result<&[u8], Error> {
    let trimmed = state.trim_ascii();
    let inner = trimmed
        .strip_prefix(b"{")
        .and_then(|rest| rest.strip_suffix(b"}"))
        .ok_or_else(|| Error::invalid("the run state must be a JSON object"))?;
    Ok(inner.trim_ascii())
}

/// Top-level object members: each one's byte span (key through value) and
/// raw key.
type Members = Vec<(std::ops::Range<usize>, Vec<u8>)>;

fn members(text: &[u8]) -> Result<Members, Error> {
    let invalid = || Error::invalid("invalid checkpoint manifest");
    let mut i = 0;
    let ws = |i: &mut usize| {
        while *i < text.len() && matches!(text[*i], b' ' | b'\t' | b'\n' | b'\r') {
            *i += 1;
        }
    };
    // A string from its opening quote; returns its raw contents.
    let string = |i: &mut usize| -> Result<Vec<u8>, Error> {
        if text.get(*i) != Some(&b'"') {
            return Err(invalid());
        }
        *i += 1;
        let start = *i;
        while *i < text.len() {
            match text[*i] {
                b'\\' => *i += 2,
                b'"' => {
                    let raw = text[start..*i].to_vec();
                    *i += 1;
                    return Ok(raw);
                }
                _ => *i += 1,
            }
        }
        Err(invalid())
    };
    ws(&mut i);
    if text.get(i) != Some(&b'{') {
        return Err(invalid());
    }
    i += 1;
    let mut out = Vec::new();
    ws(&mut i);
    if text.get(i) == Some(&b'}') {
        return Ok(out);
    }
    loop {
        ws(&mut i);
        let start = i;
        let key = string(&mut i)?;
        ws(&mut i);
        if text.get(i) != Some(&b':') {
            return Err(invalid());
        }
        i += 1;
        ws(&mut i);
        // Skip the value: strings, and nesting counted outside them.
        let mut depth = 0usize;
        loop {
            match text.get(i) {
                None => return Err(invalid()),
                Some(b'"') => {
                    string(&mut i)?;
                }
                Some(b'{' | b'[') => {
                    depth += 1;
                    i += 1;
                }
                Some(b'}' | b']') if depth > 0 => {
                    depth -= 1;
                    i += 1;
                }
                Some(b',' | b'}') if depth == 0 => break,
                Some(_) => i += 1,
            }
            if depth == 0 && matches!(text.get(i), Some(b',' | b'}')) {
                break;
            }
        }
        let mut end = i;
        while end > start && matches!(text[end - 1], b' ' | b'\t' | b'\n' | b'\r') {
            end -= 1;
        }
        out.push((start..end, key));
        match text.get(i) {
            Some(b',') => i += 1,
            Some(b'}') => {
                i += 1;
                ws(&mut i);
                return if i == text.len() {
                    Ok(out)
                } else {
                    Err(invalid())
                };
            }
            _ => return Err(invalid()),
        }
    }
}

const STORAGE_KEY: &[u8] = b"__river_arrays__";

/// A manifest's storage entry (its value's text) and the run state without
/// it. Tolerates any formatting and key order, so a tool that rewrote the
/// run state in `trainer.json` leaves it readable.
fn split_manifest(bytes: &[u8]) -> Result<(Option<&[u8]>, Vec<u8>), Error> {
    let members = members(bytes)?;
    let mut storage = None;
    let mut state = b"{".to_vec();
    for (span, key) in members {
        if key == STORAGE_KEY {
            let member = &bytes[span];
            let colon = member.iter().position(|&b| b == b':').unwrap();
            storage = Some(member[colon + 1..].trim_ascii());
            continue;
        }
        if state.len() > 1 {
            state.push(b',');
        }
        state.extend_from_slice(&bytes[span]);
    }
    state.push(b'}');
    Ok((storage, state))
}

/// A manifest's storage version (None: not a checkpoint manifest).
pub fn manifest_version(bytes: &[u8]) -> Option<u64> {
    let (storage, _) = split_manifest(bytes).ok()?;
    let storage: serde_json::Value = serde_json::from_slice(storage?).ok()?;
    storage.get("version")?.as_u64()
}

/// A version 8 manifest's index reference and run state (the object
/// without its storage entry).
pub fn parse_manifest(bytes: &[u8]) -> Result<(IndexRef, Vec<u8>), Error> {
    use serde_json::Value;
    let invalid = || Error::invalid("invalid storage version 8 manifest");
    let (storage, state) = split_manifest(bytes)?;
    let storage: Value =
        serde_json::from_slice(storage.ok_or_else(invalid)?).map_err(|_| invalid())?;
    if storage.get("version").and_then(Value::as_u64) != Some(8) {
        return Err(invalid());
    }
    let (name, offset, len, hash) = match storage.get("index").and_then(Value::as_array) {
        Some(index) => match index.as_slice() {
            [
                Value::String(name),
                Value::Number(offset),
                Value::Number(len),
                Value::String(hash),
            ] => (
                name,
                offset.as_u64().ok_or_else(invalid)?,
                len.as_u64().ok_or_else(invalid)?,
                hash,
            ),
            _ => return Err(invalid()),
        },
        None => return Err(invalid()),
    };
    crate::records::refs::check_name(name)?;
    let hash = u64::from_str_radix(hash, 16).map_err(|_| invalid())?;
    Ok((
        IndexRef {
            name: name.clone(),
            offset,
            len,
            hash,
        },
        state,
    ))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn name(i: u8) -> String {
        name_from_bytes(&[i; 16])
    }

    #[test]
    fn names_round_trip() {
        let n = new_name();
        assert_eq!(name_from_bytes(&name_bytes(&n).unwrap()), n);
        assert!(name_bytes("XYZ").is_err());
    }

    #[test]
    fn heads_round_trip_and_refuse_damage() {
        let head = Head {
            files: vec![name(1), name(2)],
            fields: br#"{"done":true}"#.to_vec(),
            spans: vec![(0, 10, 300), (1, 0, 5)],
            messages: vec![(1, 5, 7)],
            images: vec![[7u8; 32]],
        };
        let bytes = head.encode().unwrap();
        assert_eq!(Head::decode(&bytes).unwrap(), head);
        for cut in 0..bytes.len() {
            assert!(Head::decode(&bytes[..cut]).is_err());
        }
        let mut bad = bytes.clone();
        // The first span's file index points past the file table.
        let at = 4 + 4 + 32 + 4 + head.fields.len() + 4;
        bad[at] = 9;
        assert!(Head::decode(&bad).is_err());
    }

    #[test]
    fn index_round_trips() {
        let index = Index {
            files: vec![(name(1), 100), (name(2), 7)],
            heads: vec![
                HeadEntry {
                    id: "a".into(),
                    key: Some("g".into()),
                    at: (1, 0, 7),
                    hash: 42,
                },
                HeadEntry {
                    id: "b".into(),
                    key: None,
                    at: (0, 3, 9),
                    hash: 1,
                },
            ],
            state_refs: vec![(0, 0, 3)],
            state_images: vec![[9u8; 32]],
        };
        let bytes = index.encode().unwrap();
        assert_eq!(Index::decode(&bytes).unwrap(), index);
        for cut in 0..bytes.len() {
            assert!(Index::decode(&bytes[..cut]).is_err());
        }
    }

    #[test]
    fn manifests_round_trip() {
        let at = IndexRef {
            name: name(3),
            offset: 12,
            len: 34,
            hash: 0xdead_beef,
        };
        let state = br#"{"step":3,"x":{"y":[1,2]}}"#;
        let bytes = manifest(&at, state).unwrap();
        assert_eq!(manifest_version(&bytes), Some(8));
        // The run state's keys sit at the top level, beside the storage.
        let text = std::str::from_utf8(&bytes).unwrap();
        assert!(text.contains(r#"]},"step":3,"x":"#));
        let (parsed, parsed_state) = parse_manifest(&bytes).unwrap();
        assert_eq!(parsed, at);
        assert_eq!(parsed_state, state);
        let empty = manifest(&at, b" { } ").unwrap();
        assert_eq!(parse_manifest(&empty).unwrap().1, b"{}");
        assert!(manifest(&at, b"[1]").is_err());
        // Rewritten by a tool with spaces and another key order: still read.
        let rewritten = format!(
            r#"{{"step": 3, "__river_arrays__": {{"version": 8, "index": ["{}", 12, 34, "{:016x}"]}}, "x": {{"y": [1, 2], "s": "a}}\"b"}}}}"#,
            name(3),
            0xdead_beef_u64
        );
        let (parsed, parsed_state) = parse_manifest(rewritten.as_bytes()).unwrap();
        assert_eq!(parsed, at);
        assert_eq!(
            parsed_state,
            br#"{"step": 3,"x": {"y": [1, 2], "s": "a}\"b"}}"#
        );
        assert_eq!(manifest_version(rewritten.as_bytes()), Some(8));
        assert_eq!(
            manifest_version(br#"{"step": 6, "__river_arrays__": {"version": 5}}"#),
            Some(5)
        );
        assert_eq!(manifest_version(b"{}"), None);
    }
}
