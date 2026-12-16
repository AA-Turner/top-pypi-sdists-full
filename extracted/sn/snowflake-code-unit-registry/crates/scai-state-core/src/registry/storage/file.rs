//! File-per-document storage: `registry/{id}.json`.

use std::fs::{self, File};
use std::io::{ErrorKind, Write};
use std::path::{Path, PathBuf};

use rayon::prelude::*;
use serde_json::Value;

use super::{Fingerprint, StorageWrite};
use crate::error::*;
use crate::registry::{paths, LINE_ENDING};

/// What a successful put wrote: the exact file text, and the file's
/// fingerprint taken right after the rename (`None` if that `stat` failed).
#[derive(Debug)]
pub(super) struct Written {
    pub(super) text: String,
    pub(super) fingerprint: Option<Fingerprint>,
}

/// Stores each code unit as pretty-printed JSON in `{dir}/{id}.json`.
#[derive(Debug)]
pub(crate) struct FileStorage {
    dir: PathBuf,
    /// Names the sync engine's listings ([`Self::scan`],
    /// [`Self::list_file_ids`]) leave out, as `readdir` may during a
    /// concurrent rename (see [`Self::hide_from_listings`]).
    #[cfg(test)]
    hidden: std::sync::Mutex<Vec<String>>,
    /// Test-only: puts written with `durable` true / false (see
    /// [`Self::put_durability`]).
    #[cfg(test)]
    durable_puts: std::sync::atomic::AtomicUsize,
    #[cfg(test)]
    relaxed_puts: std::sync::atomic::AtomicUsize,
}

impl FileStorage {
    pub(crate) fn new(dir: PathBuf) -> Self {
        Self {
            dir,
            #[cfg(test)]
            hidden: std::sync::Mutex::new(Vec::new()),
            #[cfg(test)]
            durable_puts: std::sync::atomic::AtomicUsize::new(0),
            #[cfg(test)]
            relaxed_puts: std::sync::atomic::AtomicUsize::new(0),
        }
    }

    /// Test-only: how many puts so far asked for durable renames, and how many
    /// did not, so a test can prove which one a write path requested (the
    /// effect itself is only observable on Windows).
    #[cfg(test)]
    pub(crate) fn put_durability(&self) -> (usize, usize) {
        use std::sync::atomic::Ordering::Relaxed;
        (
            self.durable_puts.load(Relaxed),
            self.relaxed_puts.load(Relaxed),
        )
    }

    /// Test-only: make the sync engine's listings of this instance omit the
    /// files for `ids` (which still exist), the way a `readdir` racing a
    /// rename can on btrfs. An empty slice restores complete listings.
    #[cfg(test)]
    pub(super) fn hide_from_listings(&self, ids: &[&str]) {
        *self.hidden.lock().unwrap() = ids.iter().map(|id| id.to_string()).collect();
    }

    /// Whether a listing should omit `id` (see [`Self::hide_from_listings`]).
    #[cfg(test)]
    fn hidden(&self, id: &str) -> bool {
        self.hidden.lock().unwrap().iter().any(|h| h == id)
    }

    /// The registry directory holding the files.
    #[cfg(test)]
    pub(crate) fn dir(&self) -> &Path {
        &self.dir
    }

    /// Compute file path from ID.
    /// Returns `{dir}/{id}.json`
    pub(crate) fn path_for(&self, id: &str) -> PathBuf {
        self.dir.join(format!("{}.json", id))
    }

    pub(super) fn exists(&self, id: &str) -> bool {
        self.path_for(id).exists()
    }

    pub(super) fn read_raw(&self, id: &str) -> Result<Option<String>> {
        match fs::read_to_string(self.path_for(id)) {
            Ok(text) => Ok(Some(text)),
            Err(e) if e.kind() == ErrorKind::NotFound => Ok(None),
            Err(e) => Err(e.into()),
        }
    }

    pub(super) fn read_many(&self, ids: &[String]) -> Vec<Result<Option<String>>> {
        ids.par_iter().map(|id| self.read_raw(id)).collect()
    }

    /// Registry directory mtime in ns since the Unix epoch: changes whenever a
    /// file is added, removed, or replaced by rename.
    pub(super) fn dir_mtime_ns(&self) -> Result<i64> {
        Ok(mtime_ns(&fs::metadata(&self.dir)?))
    }

    /// Fingerprint of every `*.json` file, in directory order. A file that
    /// vanishes between listing and `stat` is left out; a name that is not a
    /// valid ID fails the scan (as [`Self::ids`] does).
    ///
    /// Like any listing, it can miss a file that exists throughout, or
    /// list one twice, while the directory is being modified (POSIX allows
    /// it; btrfs does it for a file renamed over mid-listing): a name
    /// missing here is not proof that its file is gone.
    ///
    /// The `stat`s run in parallel: listing is sequential, but at ~2 µs per
    /// file the stats dominate a large directory.
    pub(super) fn scan(&self) -> Result<Vec<(String, Fingerprint)>> {
        let paths = paths::json_file_paths(&self.dir)?;
        #[cfg(test)]
        let paths: Vec<PathBuf> = paths
            .into_iter()
            .filter(|path| !paths::filename_stem(path).is_ok_and(|id| self.hidden(id)))
            .collect();
        let stats: Vec<Result<Option<(String, Fingerprint)>>> = paths
            .par_iter()
            .with_min_len(256)
            .map(|path| {
                let id = paths::filename_stem(path)?;
                match fs::metadata(path) {
                    Ok(meta) => Ok(Some((id.to_string(), fingerprint(&meta)))),
                    Err(e) if e.kind() == ErrorKind::NotFound => Ok(None),
                    Err(e) => Err(e.into()),
                }
            })
            .collect();
        stats.into_iter().filter_map(Result::transpose).collect()
    }

    /// The ID and file id (inode) of every `*.json` file, from the listing
    /// alone — no `stat` per file. `None` where the listing carries no file
    /// id (non-Unix): the caller must `stat` instead. Can miss or repeat
    /// names during concurrent changes, as [`Self::scan`] can.
    pub(super) fn list_file_ids(&self) -> Result<Option<Vec<(String, u64)>>> {
        #[cfg(unix)]
        {
            use std::os::unix::fs::DirEntryExt;
            let mut out = Vec::new();
            for entry in fs::read_dir(&self.dir)? {
                let entry = entry?;
                let name = entry.file_name();
                // Same selection and naming as `paths::json_file_paths` /
                // `filename_stem`, without building a path per entry.
                let name = Path::new(&name);
                if name.extension().is_some_and(|e| e == "json") {
                    let id = paths::filename_stem(name)?;
                    #[cfg(test)]
                    if self.hidden(id) {
                        continue;
                    }
                    out.push((id.to_string(), entry.ino()));
                }
            }
            Ok(Some(out))
        }
        #[cfg(not(unix))]
        Ok(None)
    }

    /// Fingerprint of the file for `id`, or `None` if it does not exist.
    pub(super) fn fingerprint_of(&self, id: &str) -> Result<Option<Fingerprint>> {
        match fs::metadata(self.path_for(id)) {
            Ok(meta) => Ok(Some(fingerprint(&meta))),
            Err(e) if e.kind() == ErrorKind::NotFound => Ok(None),
            Err(e) => Err(e.into()),
        }
    }

    pub(super) fn ids(&self) -> Result<Vec<String>> {
        if !self.dir.exists() {
            return Ok(Vec::new());
        }
        paths::json_file_paths(&self.dir)?
            .iter()
            .map(|path| paths::filename_stem(path).map(str::to_string))
            .collect()
    }

    /// Parallel: writes are independent and syscall-bound. Callers guarantee
    /// unique IDs per batch, so no two threads touch the same unit's `.tmp`.
    ///
    /// With `record`, each successful put reports what it wrote (see
    /// [`Written`]); otherwise, and for deletes, the outcome is `Ok(None)`.
    pub(super) fn write_batch(
        &self,
        writes: &[StorageWrite<'_>],
        durable: bool,
        record: bool,
    ) -> Vec<Result<Option<Written>>> {
        #[cfg(test)]
        {
            let puts = writes
                .iter()
                .filter(|w| matches!(w, StorageWrite::Put { .. }))
                .count();
            let counter = if durable {
                &self.durable_puts
            } else {
                &self.relaxed_puts
            };
            counter.fetch_add(puts, std::sync::atomic::Ordering::Relaxed);
        }
        writes
            .par_iter()
            .map(|write| match *write {
                StorageWrite::Put { id, value } => {
                    let path = self.path_for(id);
                    let text = Self::render(value)?;
                    Self::write_text(&path, &text, durable)?;
                    Ok(record.then(|| Written {
                        fingerprint: fs::metadata(&path).ok().map(|m| fingerprint(&m)),
                        text,
                    }))
                }
                StorageWrite::Delete { id } => {
                    let path = self.path_for(id);
                    if path.exists() {
                        fs::remove_file(path)?;
                    }
                    Ok(None)
                }
            })
            .collect()
    }

    pub(super) fn sync(&self) -> Result<()> {
        // fsync-ing the directory handle makes the temp-file→rename in
        // `write_text` durable on POSIX. Windows can't open a directory
        // as a `File` (returns ERROR_ACCESS_DENIED / os error 5) and doesn't
        // need it — NTFS journals the rename — so skip the flush there.
        #[cfg(not(windows))]
        {
            if self.dir.exists() {
                let dir = File::open(&self.dir)?;
                dir.sync_all()?;
            }
        }
        Ok(())
    }

    /// The file text stored for `value`: pretty JSON plus a line ending.
    fn render(value: &Value) -> Result<String> {
        let mut text = serde_json::to_string_pretty(value)?;
        text.push_str(LINE_ENDING);
        Ok(text)
    }

    /// Low-level atomic file write: write `text` to a temp file, then rename
    /// into place. `durable` requests a crash-durable rename (see
    /// [`Self::durable_rename`]).
    fn write_text(path: &Path, text: &str, durable: bool) -> Result<()> {
        let temp_path = path.with_extension("json.tmp");
        {
            let mut file = File::create(&temp_path)?;
            file.write_all(text.as_bytes())?;
        }
        Self::durable_rename(&temp_path, path, durable)?;
        Ok(())
    }

    /// Rename `from`→`to`, making the rename itself crash-durable when `durable`.
    ///
    /// POSIX ignores `durable`: the single directory fsync in [`Self::sync`]
    /// already flushes the rename metadata for the whole batch cheaply. Windows
    /// has no directory-fsync (see `sync`), so a durable rename must be
    /// write-through — `MoveFileExW` with `MOVEFILE_WRITE_THROUGH` does not
    /// return until the move is on disk. That flush is per-rename, so only
    /// user-initiated writes request it; derived/bulk writes pass `false` and
    /// rely on NTFS journaling, keeping the large refresh path fast.
    fn durable_rename(from: &Path, to: &Path, durable: bool) -> Result<()> {
        #[cfg(windows)]
        if durable {
            return Self::write_through_rename(from, to);
        }
        #[cfg(not(windows))]
        let _ = durable;
        fs::rename(from, to)?;
        Ok(())
    }

    #[cfg(windows)]
    fn write_through_rename(from: &Path, to: &Path) -> Result<()> {
        use windows_sys::Win32::Storage::FileSystem::{
            MoveFileExW, MOVEFILE_REPLACE_EXISTING, MOVEFILE_WRITE_THROUGH,
        };
        let from_w = win32_path(from)?;
        let to_w = win32_path(to)?;
        // SAFETY: both pointers reference NUL-terminated UTF-16 buffers that
        // outlive the call; flags are valid MOVE_FILE_FLAGS constants.
        let ok = unsafe {
            MoveFileExW(
                from_w.as_ptr(),
                to_w.as_ptr(),
                MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH,
            )
        };
        if ok == 0 {
            return Err(std::io::Error::last_os_error().into());
        }
        Ok(())
    }
}

/// `path` as a NUL-terminated UTF-16 string for a Win32 file call, at any
/// length. Unless the process declares `longPathAware`, Win32 refuses a plain
/// path of `MAX_PATH` (260) characters or more with `ERROR_PATH_NOT_FOUND`
/// (os error 3), even with `LongPathsEnabled` set. So a path of 248 characters
/// or more is made absolute (`/` becomes `\`, `.` and `..` are resolved) and
/// gets the `\\?\` prefix (`\\?\UNC\` for a share), as Rust std does for its
/// own file calls. Shorter paths, and paths that already start with `\\?\` or
/// `\\.\`, are passed as they are.
#[cfg(windows)]
fn win32_path(path: &Path) -> std::io::Result<Vec<u16>> {
    use std::os::windows::ffi::OsStrExt;
    use std::path::{Component, Prefix};
    // `CreateDirectoryW`'s limit: Rust std adds the prefix from this length on.
    const LEGACY_MAX_PATH: usize = 248;
    fn prefix(path: &Path) -> Option<Prefix<'_>> {
        match path.components().next() {
            Some(Component::Prefix(p)) => Some(p.kind()),
            _ => None,
        }
    }
    fn verbatim(prefix: Prefix<'_>) -> bool {
        prefix.is_verbatim() || matches!(prefix, Prefix::DeviceNS(_))
    }
    let mut wide: Vec<u16> = path.as_os_str().encode_wide().collect();
    if !prefix(path).is_some_and(verbatim) {
        let absolute = std::path::absolute(path)?;
        let long: Vec<u16> = absolute.as_os_str().encode_wide().collect();
        if long.len() >= LEGACY_MAX_PATH {
            wide = r"\\?\".encode_utf16().collect();
            match prefix(&absolute) {
                // `\\server\share\…` becomes `\\?\UNC\server\share\…`.
                Some(Prefix::UNC(..)) => {
                    wide.extend("UNC".encode_utf16());
                    wide.extend(&long[1..]);
                }
                Some(Prefix::Disk(_)) => wide.extend(long),
                _ => wide = long,
            }
        }
    }
    wide.push(0);
    Ok(wide)
}

/// The fingerprint `stat` gives a file (see [`Fingerprint`]).
pub(super) fn fingerprint(meta: &fs::Metadata) -> Fingerprint {
    #[cfg(unix)]
    let file_id = std::os::unix::fs::MetadataExt::ino(meta);
    #[cfg(not(unix))]
    let file_id = 0;
    Fingerprint {
        size: meta.len(),
        mtime_ns: mtime_ns(meta),
        file_id,
    }
}

/// Modification time in ns since the Unix epoch (negative before it; 0 when
/// the platform reports none).
fn mtime_ns(meta: &fs::Metadata) -> i64 {
    #[cfg(unix)]
    {
        use std::os::unix::fs::MetadataExt;
        meta.mtime()
            .saturating_mul(1_000_000_000)
            .saturating_add(meta.mtime_nsec())
    }
    #[cfg(not(unix))]
    {
        use std::time::UNIX_EPOCH;
        match meta.modified() {
            Ok(t) => match t.duration_since(UNIX_EPOCH) {
                Ok(d) => i64::try_from(d.as_nanos()).unwrap_or(i64::MAX),
                Err(e) => -i64::try_from(e.duration().as_nanos()).unwrap_or(i64::MAX),
            },
            Err(_) => 0,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A new chain of eight folders under `root`, long enough that a file in
    /// it passes `MAX_PATH` (260 characters) on every OS.
    fn long_dir(root: &Path) -> PathBuf {
        let mut dir = root.to_path_buf();
        for i in 0..8 {
            dir.push(format!("{i}{}", "d".repeat(39)));
        }
        fs::create_dir_all(&dir).unwrap();
        dir
    }

    /// Durable and plain writes both replace an existing file on a path longer
    /// than `MAX_PATH` and leave no temp file. On Windows the durable one is
    /// the write-through `MoveFileExW` with `MOVEFILE_REPLACE_EXISTING`;
    /// elsewhere both are a plain `rename`, with no path conversion.
    #[test]
    fn a_write_replaces_a_file_on_a_long_path() {
        let root = tempfile::tempdir().unwrap();
        let path = long_dir(root.path()).join("unit.json");
        assert!(path.as_os_str().len() > 260, "{}", path.display());
        for durable in [true, false] {
            FileStorage::write_text(&path, "first", durable).unwrap();
            FileStorage::write_text(&path, "second", durable).unwrap();
            assert_eq!(fs::read_to_string(&path).unwrap(), "second");
            assert!(!path.with_extension("json.tmp").exists());
        }
    }

    /// A rename onto a folder fails: the error is returned and the folder is
    /// left alone. The next write reuses the same temp file name, so once the
    /// target is free it lands and no temp file is left.
    #[test]
    fn a_failed_rename_keeps_the_target_and_the_next_write_cleans_up() {
        let root = tempfile::tempdir().unwrap();
        let path = long_dir(root.path()).join("unit.json");
        let blocker = path.join("child");
        fs::create_dir_all(&blocker).unwrap();
        for durable in [true, false] {
            assert!(FileStorage::write_text(&path, "text", durable).is_err());
            assert!(blocker.is_dir());
        }

        fs::remove_dir_all(&path).unwrap();
        FileStorage::write_text(&path, "text", true).unwrap();
        assert_eq!(fs::read_to_string(&path).unwrap(), "text");
        assert!(!path.with_extension("json.tmp").exists());
    }

    #[cfg(windows)]
    mod on_windows {
        use super::super::win32_path;
        use std::path::Path;

        /// Two folder names that together pass `MAX_PATH`.
        fn deep(separator: &str) -> String {
            ["d".repeat(150), "e".repeat(150)].join(separator)
        }

        /// An absolute drive path of exactly `len` UTF-16 units: `C:\` and
        /// folders of at most 100 `d`s.
        fn disk_path(len: usize) -> String {
            let body: String = (0..len - 3)
                .map(|i| if i % 101 == 100 { '\\' } else { 'd' })
                .collect();
            format!(r"C:\{body}")
        }

        /// The text of the `win32_path` of `path`, without its NUL.
        fn win32(path: &str) -> String {
            let wide = win32_path(Path::new(path)).unwrap();
            let text = wide.strip_suffix(&[0]).unwrap();
            String::from_utf16(text).unwrap()
        }

        #[test]
        fn a_short_path_is_passed_as_it_is() {
            assert_eq!(win32(r"C:\registry\a.json"), r"C:\registry\a.json");
            assert_eq!(win32(r"registry\a.json"), r"registry\a.json");
        }

        #[test]
        fn a_path_below_the_threshold_is_passed_as_it_is() {
            let path = disk_path(247);
            assert_eq!(path.len(), 247);
            assert_eq!(win32(&path), path);
        }

        #[test]
        fn a_path_at_or_above_the_threshold_gets_the_extended_length_prefix() {
            for len in [248, 259, 260, 261, 400] {
                let path = disk_path(len);
                assert_eq!(path.len(), len);
                assert_eq!(win32(&path), format!(r"\\?\{path}"), "{len} units");
            }
        }

        #[test]
        fn a_long_disk_path_gets_the_extended_length_prefix() {
            let path = format!("C:/{}/./registry/a.json", deep("/"));
            let expected = format!(r"\\?\C:\{}\registry\a.json", deep(r"\"));
            assert_eq!(win32(&path), expected);
        }

        /// `\\?\` turns off Win32 path parsing, so `.`, `..` and `/` must be
        /// resolved before the prefix is added.
        #[test]
        fn dots_and_forward_slashes_are_resolved_before_the_prefix() {
            let path = format!("C:/x/../{}/./registry/../a.json", deep("/"));
            let expected = format!(r"\\?\C:\{}\a.json", deep(r"\"));
            assert_eq!(win32(&path), expected);
        }

        #[test]
        fn a_long_file_name_gets_the_extended_length_prefix() {
            let path = format!(r"C:\registry\{}.json", "f".repeat(250));
            assert_eq!(win32(&path), format!(r"\\?\{path}"));
        }

        #[test]
        fn a_long_chain_of_short_folders_gets_the_extended_length_prefix() {
            let folders: Vec<String> = (0..60).map(|i| format!("dir{i:02}")).collect();
            let path = format!(r"C:\{}\a.json", folders.join(r"\"));
            assert_eq!(win32(&path), format!(r"\\?\{path}"));
        }

        #[test]
        fn a_long_relative_path_is_made_absolute_against_the_current_folder() {
            let relative = format!(r"{}\a.json", deep(r"\"));
            let cwd = std::env::current_dir().unwrap();
            let expected = format!(r"\\?\{}\{relative}", cwd.display());
            assert_eq!(win32(&relative), expected);
        }

        #[test]
        fn a_long_share_path_gets_the_unc_extended_length_prefix() {
            let path = format!(r"\\server\share\{}\a.json", deep(r"\"));
            let expected = format!(r"\\?\UNC\server\share\{}\a.json", deep(r"\"));
            assert_eq!(win32(&path), expected);
        }

        #[test]
        fn verbatim_and_device_paths_are_passed_as_they_are() {
            let paths = [
                format!(r"\\?\C:\{}\a.json", deep(r"\")),
                format!(r"\\?\UNC\server\share\{}\a.json", deep(r"\")),
                format!(r"\\.\C:\{}\a.json", deep(r"\")),
            ];
            for path in paths {
                assert_eq!(win32(&path), path);
            }
        }

        /// The threshold counts UTF-16 units, as Win32 does: U+65E5 is one
        /// unit (three UTF-8 bytes), U+1F600 is two units (one `char`).
        #[test]
        fn the_threshold_counts_utf16_units() {
            let below = format!(r"C:\{}", "\u{65e5}".repeat(244));
            assert_eq!(win32(&below), below);
            let at = format!(r"C:\{}d", "\u{1f600}".repeat(122));
            assert_eq!(at.chars().count(), 126);
            assert_eq!(win32(&at), format!(r"\\?\{at}"));
        }

        #[test]
        fn converting_twice_gives_the_same_path() {
            let paths = [
                format!("C:/{}/./a.json", deep("/")),
                format!(r"\\server\share\{}\a.json", deep(r"\")),
                format!(r"{}\a.json", deep(r"\")),
                disk_path(247),
            ];
            for path in paths {
                let once = win32(&path);
                assert_eq!(win32(&once), once);
            }
        }
    }
}
