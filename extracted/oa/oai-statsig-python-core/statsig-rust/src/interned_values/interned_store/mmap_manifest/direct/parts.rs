//! Each part is an independent rkyv archive. Offsets are relative to that file.
use super::super::{finish_mmap_temp_file, new_mmap_temp_file};
use super::{archive_path, file_error};
use crate::{
    StatsigErr,
    interned_values::mmap_data_v3::{ConfigEntry, ConfigPart, MmapDataV3},
};
use rkyv::{
    api::high::{HighSerializer, to_bytes_in},
    rancor::Error,
    ser::{allocator::ArenaHandle, writer::IoWriter},
};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::{
    io::{self, BufWriter, Write},
    path::{Path, PathBuf},
};
use tempfile::NamedTempFile;

pub(super) const MAX_FILES: usize = 64;

#[derive(Deserialize, Serialize)]
pub(super) struct FileReference {
    pub(super) name: String,
    pub(super) len: u64,
    pub(super) sha256: [u8; 32],
}

pub(super) fn generation(files: &[FileReference]) -> [u8; 32] {
    if let [only] = files {
        return only.sha256;
    }
    let mut hash = Sha256::new();
    for file in files {
        hash.update(file.sha256);
    }
    hash.finalize().into()
}

pub(super) fn part_path(path: &Path, alternate: bool, index: usize) -> PathBuf {
    let suffix = if index == 0 {
        "main.mmap".into()
    } else {
        format!("configs-{index}.mmap")
    };
    archive_path(path, alternate).with_extension(suffix)
}

pub(super) struct StagedFile {
    pub(super) file: NamedTempFile,
    pub(super) len: u64,
    pub(super) sha256: [u8; 32],
}

struct ArchiveWriter {
    // Size probes run the same serializer without disk I/O or hashing.
    output: Option<BufWriter<NamedTempFile>>,
    remaining: u64,
    digest: Sha256,
    overflow: bool,
}

impl Write for ArchiveWriter {
    fn write(&mut self, bytes: &[u8]) -> io::Result<usize> {
        if bytes.len() as u64 > self.remaining {
            self.overflow = true;
            return Err(io::Error::other(
                "Evaluator mmap exceeds archive size limit",
            ));
        }
        if let Some(file) = &mut self.output {
            file.write_all(bytes)?;
            self.digest.update(bytes);
        }
        self.remaining -= bytes.len() as u64;
        Ok(bytes.len())
    }

    fn flush(&mut self) -> io::Result<()> {
        self.output.as_mut().map_or(Ok(()), Write::flush)
    }
}

type Serializer<'a, 'b> = HighSerializer<IoWriter<&'a mut ArchiveWriter>, ArenaHandle<'b>, Error>;

impl ArchiveWriter {
    fn new(file: Option<NamedTempFile>, limit: u64) -> Self {
        Self {
            output: file.map(|f| BufWriter::with_capacity(1024 * 1024, f)),
            remaining: limit,
            digest: Sha256::new(),
            overflow: false,
        }
    }

    fn encode(
        &mut self,
        data: &impl for<'a, 'b> rkyv::Serialize<Serializer<'a, 'b>>,
    ) -> Result<bool, StatsigErr> {
        match to_bytes_in::<_, Error>(data, IoWriter::new(&mut *self)).map(drop) {
            Ok(_) => Ok(true),
            Err(_) if self.overflow => Ok(false),
            Err(e) => Err(StatsigErr::SerializationError(e.to_string())),
        }
    }
}

fn stage_file(
    path: &Path,
    data: &impl for<'a, 'b> rkyv::Serialize<Serializer<'a, 'b>>,
    limit: u64,
) -> Result<Option<StagedFile>, StatsigErr> {
    let mut writer = ArchiveWriter::new(Some(new_mmap_temp_file(path)?), limit);
    if !writer.encode(data)? {
        return Ok(None);
    }
    let file = writer
        .output
        .unwrap()
        .into_inner()
        .map_err(|e| file_error(e.into_error()))?;
    finish_mmap_temp_file(&file)?;
    Ok(Some(StagedFile {
        file,
        len: limit - writer.remaining,
        sha256: writer.digest.finalize().into(),
    }))
}

fn oversized(subject: &str) -> StatsigErr {
    StatsigErr::SerializationError(format!("{subject} exceeds evaluator archive size limit"))
}

// Find the longest prefix that fits, including the root, proofs and alignment.
// Exponential search bounds the work when only a few configs fit per file.
fn fitting_prefix(entries: &[ConfigEntry], limit: u64) -> Result<usize, StatsigErr> {
    let fits = |n| ArchiveWriter::new(None, limit).encode(&ConfigPart::new(&entries[..n]));
    let (mut low, mut high) = (0, 1);
    while fits(high)? {
        low = high;
        if low == entries.len() {
            return Ok(low);
        }
        high = (high * 2).min(entries.len());
    }
    if low == 0 {
        return Err(oversized("Individual dynamic config"));
    }
    while low + 1 < high {
        let mid = low + (high - low) / 2;
        if fits(mid)? {
            low = mid;
        } else {
            high = mid;
        }
    }
    Ok(low)
}

pub(super) fn stage(
    path: &Path,
    mut data: MmapDataV3,
    limit: u64,
) -> Result<Vec<StagedFile>, StatsigErr> {
    if let Some(file) = stage_file(path, &data, limit)? {
        return Ok(vec![file]);
    }
    let entries = data.take_configs();
    let mut rest = entries.as_slice();
    let main = stage_file(path, &data, limit)?.ok_or_else(|| oversized("Shared data"))?;
    let mut files = vec![main];
    while !rest.is_empty() {
        if files.len() >= MAX_FILES {
            return Err(StatsigErr::InvalidOperation(
                "Too many evaluator mmap files".into(),
            ));
        }
        let n = fitting_prefix(rest, limit)?;
        let file = stage_file(path, &ConfigPart::new(&rest[..n]), limit)?
            .ok_or_else(|| oversized("Config part"))?;
        files.push(file);
        rest = &rest[n..];
    }
    Ok(files)
}
