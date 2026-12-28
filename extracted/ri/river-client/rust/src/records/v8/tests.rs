use std::collections::HashSet;
use std::fs;

use super::*;

fn store(dir: &Path) -> Store {
    Store::open(dir, true, 4)
}

fn segments(dir: &Path) -> HashSet<String> {
    fs::read_dir(dir)
        .unwrap()
        .filter_map(|e| {
            let name = e.unwrap().file_name().into_string().unwrap();
            name.strip_prefix("trainer-segment-")
                .and_then(|n| n.strip_suffix(".bin"))
                .map(str::to_owned)
        })
        .collect()
}

fn head(id: &str, key: &str, spans: Vec<Ref>, messages: Vec<Ref>) -> NewHead {
    NewHead {
        id: id.into(),
        key: Some(key.into()),
        fields: format!(r#"{{"id":"{id}"}}"#).into_bytes(),
        spans,
        messages,
        files: vec![],
        arrays: vec![],
        images: vec![],
    }
}

fn no_pins() -> HashSet<String> {
    HashSet::new()
}

#[test]
fn blobs_read_back_and_keys_get_their_own_files() {
    let dir = tempfile::tempdir().unwrap();
    let s = store(dir.path());
    let a = s.write(Some("g1"), &[b"hello", b"", b"world!"]).unwrap();
    let b = s.write(Some("g2"), &[b"other"]).unwrap();
    let c = s.write(Some("g1"), &[b"more"]).unwrap();
    assert_eq!(a[0].0, a[2].0);
    assert_eq!(a[0].0, c[0].0);
    assert_ne!(a[0].0, b[0].0);
    assert_eq!((a[2].1, a[2].2), (5, 6));
    assert_eq!(c[0].1, 11);
    let got = s.read(&[a[0], a[1], a[2], b[0], c[0]]).unwrap();
    assert_eq!(
        got,
        vec![
            b"hello".to_vec(),
            vec![],
            b"world!".to_vec(),
            b"other".to_vec(),
            b"more".to_vec()
        ]
    );
    // Past what was written: refused, not read.
    assert!(s.read(&[(a[0].0, 10, 100)]).is_err());
}

#[test]
fn a_commit_restores_as_references() {
    let dir = tempfile::tempdir().unwrap();
    let s = store(dir.path());
    let arrays = s.write(Some("g"), &[&[1u8; 100], &[2u8; 50]]).unwrap();
    let meta = s.write(Some("g"), &[b"span0", b"span1"]).unwrap();
    let messages = s.write(Some("g"), &[b"m0"]).unwrap();
    let journal = s.write(None, &[b"datum"]).unwrap();
    let stats = s
        .commit(
            vec![
                head("r1", "g", meta.clone(), messages.clone()),
                head("r2", "g", vec![meta[1]], vec![]),
            ],
            &[],
            br#"{"step":1}"#,
            &journal,
            &[],
            &no_pins(),
        )
        .unwrap();
    assert_eq!(stats.heads_written, 2);
    assert!(stats.written_bytes > 0);
    drop(s);

    let s = store(dir.path());
    let restored = s.restore().unwrap().unwrap();
    assert_eq!(restored.state, br#"{"step":1}"#);
    assert_eq!(restored.ids, vec!["r1", "r2"]);
    assert_eq!(restored.span_starts, vec![0, 2, 3]);
    assert_eq!(restored.message_starts, vec![0, 1, 1]);
    let spans = s.read(&restored.spans).unwrap();
    assert_eq!(
        spans,
        vec![b"span0".to_vec(), b"span1".to_vec(), b"span1".to_vec()]
    );
    assert_eq!(s.read(&restored.messages).unwrap(), vec![b"m0".to_vec()]);
    assert_eq!(
        s.read(&restored.state_refs).unwrap(),
        vec![b"datum".to_vec()]
    );
    assert_eq!(restored.fields[1], br#"{"id":"r2"}"#);
    // The arrays nothing committed names are still there until collected:
    // the restored store owns them now and nothing pins them.
    let _ = arrays;
}

#[test]
fn unchanged_heads_are_not_written_again_and_kept_heads_stay() {
    let dir = tempfile::tempdir().unwrap();
    let s = store(dir.path());
    let meta = s.write(Some("g"), &[b"a", b"b"]).unwrap();
    s.commit(
        vec![
            head("r1", "g", meta.clone(), vec![]),
            head("r2", "g", vec![meta[1]], vec![]),
        ],
        &[],
        b"{}",
        &[],
        &[],
        &no_pins(),
    )
    .unwrap();
    // r1 the same, r2 kept by id: only the index is new.
    let stats = s
        .commit(
            vec![head("r1", "g", meta.clone(), vec![])],
            &["r2".into()],
            b"{}",
            &[],
            &[],
            &no_pins(),
        )
        .unwrap();
    assert_eq!((stats.heads_written, stats.heads_unchanged), (0, 1));
    assert_eq!(stats.written_bytes, stats.index_bytes);
    // A kept rollout with no committed head is refused.
    assert!(
        s.commit(vec![], &["nope".into()], b"{}", &[], &[], &no_pins())
            .is_err()
    );
    // So is a rollout named twice.
    assert!(
        s.commit(
            vec![head("r1", "g", vec![], vec![])],
            &["r1".into()],
            b"{}",
            &[],
            &[],
            &no_pins()
        )
        .is_err()
    );
}

#[test]
fn files_go_when_nothing_committed_or_pinned_names_them() {
    let dir = tempfile::tempdir().unwrap();
    let s = store(dir.path());
    let g1 = s.write(Some("g1"), &[b"one"]).unwrap();
    let g2 = s.write(Some("g2"), &[b"two"]).unwrap();
    s.close_key(Some("g1"));
    s.close_key(Some("g2"));
    s.commit(
        vec![
            head("a", "g1", g1.clone(), vec![]),
            head("b", "g2", g2.clone(), vec![]),
        ],
        &[],
        b"{}",
        &[],
        &[],
        &no_pins(),
    )
    .unwrap();
    let names = s.names(&[g1[0].0, g2[0].0]).unwrap();
    let before = segments(dir.path());
    assert!(names.iter().all(|n| before.contains(n)));
    // Group g1 trained: its rollout leaves the checkpoint, and its file goes
    // unless something in memory still pins it.
    let pins: HashSet<String> = [names[0].clone()].into();
    s.commit(vec![], &["b".into()], b"{}", &[], &[], &pins)
        .unwrap();
    assert!(segments(dir.path()).contains(&names[0]));
    let stats = s
        .commit(vec![], &["b".into()], b"{}", &[], &[], &no_pins())
        .unwrap();
    assert!(stats.deleted.contains(&names[0]));
    let after = segments(dir.path());
    assert!(!after.contains(&names[0]));
    assert!(after.contains(&names[1]));
    // g2's file (its data, and b's head appended after it: g2 was finished,
    // so its last file took the head) and one index: each commit's replaces
    // the last.
    assert_eq!(after.len(), 2);
}

#[test]
fn a_reference_must_be_written_and_durable() {
    let dir = tempfile::tempdir().unwrap();
    let s = store(dir.path());
    let r = s.write(Some("g"), &[b"abc"]).unwrap();
    let past = (r[0].0, 0, 4);
    assert!(
        s.commit(
            vec![head("x", "g", vec![past], vec![])],
            &[],
            b"{}",
            &[],
            &[],
            &no_pins()
        )
        .is_err()
    );
    assert!(
        s.commit(vec![], &[], b"{}", &[past], &[], &no_pins())
            .is_err()
    );
    // A failed commit leaves no manifest.
    assert!(s.restore().unwrap().is_none());
}

#[test]
fn an_adopted_file_keeps_its_name_and_takes_reported_lengths() {
    let worker_dir = tempfile::tempdir().unwrap();
    let run = tempfile::tempdir().unwrap();
    let worker = store(worker_dir.path());
    let r = worker.write(Some("g"), &[b"turn-one"]).unwrap();
    let synced = worker.sync().unwrap();
    let (name, len) = synced[0].clone();
    assert_eq!(len, 8);
    let trainer = store(run.path());
    let path = worker_dir.path().join(segment_file(&name));
    let file = trainer.adopt(&path, len).unwrap();
    assert_eq!(trainer.names(&[file]).unwrap(), vec![name.clone()]);
    let local = (file, r[0].1, r[0].2);
    assert_eq!(trainer.read(&[local]).unwrap(), vec![b"turn-one".to_vec()]);
    // More bytes arrive, synced and reported (adopted again): the commit
    // names them with nothing left to sync.
    let r2 = worker.write(Some("g"), &[b"two"]).unwrap();
    worker.sync().unwrap();
    let local2 = (file, r2[0].1, r2[0].2);
    trainer.adopt(&path, 11).unwrap();
    trainer
        .commit(
            vec![head("x", "g", vec![local, local2], vec![])],
            &[],
            b"{}",
            &[],
            &[],
            &no_pins(),
        )
        .unwrap();
    // Adopting again is a no-op; a different file under the name is refused.
    trainer.adopt(&path, 11).unwrap();
    let other = tempfile::tempdir().unwrap();
    let fake = other.path().join(segment_file(&name));
    fs::write(&fake, b"something else").unwrap();
    assert!(trainer.adopt(&fake, 14).is_err());
}

#[test]
fn a_linked_adoption_refuses_a_file_it_cannot_link() {
    // Bind mounts of one device fail a link with EXDEV like separate file
    // systems: the decision follows the link, never the device id.
    let worker_dir = tempfile::tempdir().unwrap();
    let run = tempfile::tempdir().unwrap();
    let worker = store(worker_dir.path());
    worker.write(Some("g"), &[b"turn-one"]).unwrap();
    let (name, _) = worker.sync().unwrap()[0].clone();
    let path = worker_dir.path().join(segment_file(&name));
    let trainer = store(run.path());
    super::LINKS_CROSS_FILE_SYSTEMS.with(|cross| cross.set(true));
    let refused = trainer.adopt_linked(&path);
    super::LINKS_CROSS_FILE_SYSTEMS.with(|cross| cross.set(false));
    assert!(matches!(refused, Err(Error::Unsupported(_))));
    // Nothing was created under the name: no empty copy to fill later.
    assert!(!run.path().join(segment_file(&name)).exists());
    // Where it links, it adopts.
    let file = trainer.adopt_linked(&path).unwrap();
    assert_eq!(trainer.names(&[file]).unwrap(), vec![name]);
}

#[test]
fn an_adopted_file_is_adopted_again_after_its_source_is_removed() {
    let worker_dir = tempfile::tempdir().unwrap();
    let run = tempfile::tempdir().unwrap();
    let worker = store(worker_dir.path());
    let r = worker.write(Some("g"), &[b"one", b"two"]).unwrap();
    let (name, _) = worker.sync().unwrap()[0].clone();
    let path = worker_dir.path().join(segment_file(&name));
    let trainer = store(run.path());
    let file = trainer.adopt_linked(&path).unwrap();
    // The worker exits and removes its directory; a reference it sent before
    // is received after.
    fs::remove_file(&path).unwrap();
    let since = trainer.begin();
    assert_eq!(trainer.adopt_linked(&path).unwrap(), file);
    // Adopted again, the file is touched: a collection whose pins were taken
    // before spares it.
    assert!(trainer.collect_since(&no_pins(), since).unwrap().is_empty());
    let second = (file, r[1].1, r[1].2);
    assert_eq!(trainer.read(&[second]).unwrap(), vec![b"two".to_vec()]);
    // Collected here too, the bytes are nowhere: adopting it fails rather
    // than naming a file that is gone.
    assert_eq!(trainer.collect(&no_pins()).unwrap(), vec![name]);
    let gone = trainer.adopt_linked(&path);
    assert!(
        matches!(&gone, Err(Error::Io(error)) if error.kind() == std::io::ErrorKind::NotFound),
        "{gone:?}"
    );
    assert!(trainer.read(&[second]).is_err());
}

#[test]
fn a_copy_is_not_adopted_again_after_its_source_is_removed() {
    // A copy is filled from its source as bytes become durable: without the
    // source it may lack bytes a reference names.
    let worker_dir = tempfile::tempdir().unwrap();
    let run = tempfile::tempdir().unwrap();
    let worker = store(worker_dir.path());
    let first = worker.write(Some("g"), &[b"first"]).unwrap();
    let (name, len) = worker.sync().unwrap()[0].clone();
    let path = worker_dir.path().join(segment_file(&name));
    let trainer = store(run.path());
    super::LINKS_CROSS_FILE_SYSTEMS.with(|cross| cross.set(true));
    let file = trainer.adopt(&path, len).unwrap();
    super::LINKS_CROSS_FILE_SYSTEMS.with(|cross| cross.set(false));
    trainer
        .commit(
            vec![head("x", "g", vec![(file, first[0].1, first[0].2)], vec![])],
            &[],
            b"{}",
            &[],
            &[],
            &no_pins(),
        )
        .unwrap();
    // More is copied by a read, never committed.
    let second = worker.write(Some("g"), &[b"second"]).unwrap();
    let second = (file, second[0].1, second[0].2);
    assert_eq!(trainer.read(&[second]).unwrap(), vec![b"second".to_vec()]);
    drop(trainer);
    // Restored, the copy is a file like any other in the directory, and a
    // read past its committed bytes takes it for another store's.
    let trainer = store(run.path());
    trainer.restore().unwrap().unwrap();
    assert_eq!(trainer.read(&[second]).unwrap(), vec![b"second".to_vec()]);
    worker.write(Some("g"), &[b"third"]).unwrap();
    fs::remove_file(&path).unwrap();
    // It lacks what its source held last: not adopted without the source.
    for adopted in [trainer.adopt_linked(&path), trainer.adopt(&path, 16)] {
        assert!(
            matches!(&adopted, Err(Error::Io(error)) if error.kind() == std::io::ErrorKind::NotFound),
            "{adopted:?}"
        );
    }
}

#[test]
fn a_copy_made_now_is_not_adopted_again_after_its_source_is_removed() {
    let worker_dir = tempfile::tempdir().unwrap();
    let run = tempfile::tempdir().unwrap();
    let worker = store(worker_dir.path());
    worker.write(Some("g"), &[b"turn-one"]).unwrap();
    let (name, len) = worker.sync().unwrap()[0].clone();
    let path = worker_dir.path().join(segment_file(&name));
    let trainer = store(run.path());
    super::LINKS_CROSS_FILE_SYSTEMS.with(|cross| cross.set(true));
    trainer.adopt(&path, len).unwrap();
    super::LINKS_CROSS_FILE_SYSTEMS.with(|cross| cross.set(false));
    fs::remove_file(&path).unwrap();
    assert!(matches!(trainer.adopt(&path, len), Err(Error::Io(_))));
}

#[test]
fn a_link_is_adopted_without_a_source_only_from_where_it_was_linked() {
    // The same name in two directories, one file a copy of the other's
    // first bytes: a link to the copy does not stand for the other.
    for found_a_copy in [false, true] {
        let writer_dir = tempfile::tempdir().unwrap();
        let copy_dir = tempfile::tempdir().unwrap();
        let run = tempfile::tempdir().unwrap();
        let writer = store(writer_dir.path());
        writer.write(Some("g"), &[b"first"]).unwrap();
        let (name, len) = writer.sync().unwrap()[0].clone();
        let source = writer_dir.path().join(segment_file(&name));
        let copy = copy_dir.path().join(segment_file(&name));
        fs::copy(&source, &copy).unwrap();
        let trainer = store(run.path());
        let file = trainer.adopt_linked(&copy).unwrap();
        writer.write(Some("g"), &[b"second"]).unwrap();
        if found_a_copy {
            // Adopted from the writer too while its file is there: a copy
            // of that, and no longer a link once it is gone.
            trainer.adopt(&source, len).unwrap();
        }
        fs::remove_file(&source).unwrap();
        assert!(matches!(trainer.adopt_linked(&source), Err(Error::Io(_))));
        assert!(matches!(trainer.adopt(&source, len), Err(Error::Io(_))));
        fs::remove_file(&copy).unwrap();
        let again = trainer.adopt_linked(&copy);
        if found_a_copy {
            assert!(matches!(again, Err(Error::Io(_))));
        } else {
            // From where it was linked, it is adopted again.
            assert_eq!(again.unwrap(), file);
        }
    }
}

#[test]
fn restore_refuses_damage() {
    let dir = tempfile::tempdir().unwrap();
    let s = store(dir.path());
    let r = s.write(Some("g"), &[b"abc"]).unwrap();
    s.commit(
        vec![head("x", "g", r.clone(), vec![])],
        &[],
        b"{}",
        &[],
        &[],
        &no_pins(),
    )
    .unwrap();
    // Flip a byte of the head record (the last bytes of g's file).
    let name = s.names(&[r[0].0]).unwrap().remove(0);
    let path = dir.path().join(segment_file(&name));
    let mut bytes = fs::read(&path).unwrap();
    let last = bytes.len() - 1;
    bytes[last] ^= 1;
    fs::write(&path, bytes).unwrap();
    assert!(store(dir.path()).restore().is_err());
}

#[test]
fn bytes_past_the_committed_length_are_never_named() {
    let dir = tempfile::tempdir().unwrap();
    let s = store(dir.path());
    let a = s.write(Some("g"), &[b"kept"]).unwrap();
    s.commit(
        vec![head("x", "g", a.clone(), vec![])],
        &[],
        b"{}",
        &[],
        &[],
        &no_pins(),
    )
    .unwrap();
    // A save that never committed appended to the same file.
    s.write(Some("g"), &[b"lost"]).unwrap();
    drop(s);
    let s = store(dir.path());
    let restored = s.restore().unwrap().unwrap();
    let file = restored.spans[0].0;
    assert_eq!(s.read(&restored.spans).unwrap(), vec![b"kept".to_vec()]);
    // A reference into the uncommitted tail is refused at commit.
    let tail = (file, 1_000, 4);
    assert!(
        s.commit(
            vec![head("y", "g", vec![tail], vec![])],
            &["x".into()],
            b"{}",
            &[],
            &[],
            &no_pins()
        )
        .is_err()
    );
}

#[test]
fn stray_files_of_a_restored_directory_are_collected() {
    let dir = tempfile::tempdir().unwrap();
    let s = store(dir.path());
    let a = s.write(Some("g"), &[b"kept"]).unwrap();
    s.commit(
        vec![head("x", "g", a, vec![])],
        &[],
        b"{}",
        &[],
        &[],
        &no_pins(),
    )
    .unwrap();
    let stray = format::new_name();
    fs::write(dir.path().join(segment_file(&stray)), b"left by a crash").unwrap();
    drop(s);
    let s = store(dir.path());
    s.restore().unwrap();
    let deleted = s.collect(&no_pins()).unwrap();
    assert_eq!(deleted, vec![stray]);
}

#[test]
fn many_keys_write_through_a_few_handles() {
    let dir = tempfile::tempdir().unwrap();
    let s = Store::open(dir.path(), false, 2);
    let mut refs = Vec::new();
    for round in 0..3 {
        for g in 0..10 {
            let blob = format!("{g}:{round}");
            refs.push((
                s.write(Some(&format!("g{g}")), &[blob.as_bytes()]).unwrap()[0],
                blob,
            ));
        }
    }
    assert!(s.inner.lock().unwrap().open_handles <= 2);
    let got = s
        .read(&refs.iter().map(|(r, _)| *r).collect::<Vec<_>>())
        .unwrap();
    for ((_, want), got) in refs.iter().zip(got) {
        assert_eq!(want.as_bytes(), got.as_slice());
    }
    assert_eq!(segments(dir.path()).len(), 10);
}

#[test]
fn an_older_storage_version_is_not_restored_and_its_files_are_not_touched() {
    let dir = tempfile::tempdir().unwrap();
    let old = format::new_name();
    fs::write(dir.path().join(segment_file(&old)), b"v5 records").unwrap();
    fs::write(
        dir.path().join(MANIFEST),
        br#"{"step":3,"__river_arrays__":{"version":5,"segments":{}}}"#,
    )
    .unwrap();
    let s = store(dir.path());
    assert!(matches!(s.restore(), Err(Error::Unsupported(_))));
    assert!(s.collect(&no_pins()).unwrap().is_empty());
    assert!(segments(dir.path()).contains(&old));
}

#[test]
fn files_a_head_reaches_through_its_records_stay() {
    let dir = tempfile::tempdir().unwrap();
    let s = store(dir.path());
    // An array in one group's file, named only inside span metadata written
    // to another's.
    let array = s.write(Some("arrays"), &[b"tokens"]).unwrap();
    s.close_key(Some("arrays"));
    let meta = s.write(Some("g"), &[b"{\"ref\":...}"]).unwrap();
    let mut h = head("x", "g", meta, vec![]);
    h.files = vec![array[0].0];
    s.commit(vec![h], &[], b"{}", &[], &[], &no_pins()).unwrap();
    let name = s.names(&[array[0].0]).unwrap().remove(0);
    assert!(segments(dir.path()).contains(&name));
    drop(s);
    let s = store(dir.path());
    let restored = s.restore().unwrap().unwrap();
    // The head's files come back with it: its metadata's and the array's.
    assert_eq!(restored.file_starts, vec![0, 2]);
    let names = s.names(&restored.files).unwrap();
    assert!(names.contains(&name));
    assert!(s.collect(&no_pins()).unwrap().is_empty());
    assert!(segments(dir.path()).contains(&name));
}

#[test]
fn heads_of_a_finished_group_append_to_its_last_file() {
    let dir = tempfile::tempdir().unwrap();
    let s = store(dir.path());
    let meta = s.write(Some("g"), &[b"span"]).unwrap();
    s.close_key(Some("g"));
    for step in 0..5 {
        let mut h = head("x", "g", meta.clone(), vec![]);
        h.fields = format!("{{\"step\":{step}}}").into_bytes();
        s.commit(vec![h], &[], b"{}", &[], &[], &no_pins()).unwrap();
    }
    // The group's one file and the index: no file per save.
    assert_eq!(segments(dir.path()).len(), 2);
    let restored = store(dir.path()).restore().unwrap().unwrap();
    assert_eq!(restored.fields[0], br#"{"step":4}"#);
}

type Written = std::sync::Arc<Mutex<Vec<(Ref, Vec<u8>)>>>;

#[test]
fn writers_keep_writing_while_commits_run() {
    let dir = tempfile::tempdir().unwrap();
    let s = std::sync::Arc::new(Store::open(dir.path(), false, 3));
    let stop = std::sync::Arc::new(std::sync::atomic::AtomicBool::new(false));
    let written: Written = Default::default();
    let threads: Vec<_> = (0..6)
        .map(|t| {
            let (s, stop, written) = (s.clone(), stop.clone(), written.clone());
            std::thread::spawn(move || {
                let mut n = 0u32;
                while !stop.load(std::sync::atomic::Ordering::Relaxed) {
                    let blob = format!("t{t}-{n}").into_bytes();
                    let key = format!("g{}", (t as u32 * 7 + n) % 9);
                    let r = s.write(Some(&key), &[&blob]).unwrap()[0];
                    written.lock().unwrap().push((r, blob));
                    n += 1;
                }
            })
        })
        .collect();
    for step in 0..20 {
        let refs: Vec<(Ref, Vec<u8>)> = written.lock().unwrap().clone();
        let spans: Vec<Ref> = refs.iter().map(|(r, _)| *r).collect();
        s.commit(
            vec![head("all", "heads", spans, vec![])],
            &[],
            format!("{{\"step\":{step}}}").as_bytes(),
            &[],
            &[],
            &no_pins(),
        )
        .unwrap();
    }
    stop.store(true, std::sync::atomic::Ordering::Relaxed);
    for t in threads {
        t.join().unwrap();
    }
    let refs: Vec<(Ref, Vec<u8>)> = written.lock().unwrap().clone();
    let got = s
        .read(&refs.iter().map(|(r, _)| *r).collect::<Vec<_>>())
        .unwrap();
    for ((_, want), got) in refs.iter().zip(got) {
        assert_eq!(want, &got);
    }
    let restored = store(dir.path()).restore().unwrap().unwrap();
    assert_eq!(restored.state, br#"{"step":19}"#);
}

#[test]
fn a_commit_makes_adopted_bytes_durable_without_reports() {
    let worker_dir = tempfile::tempdir().unwrap();
    let run = tempfile::tempdir().unwrap();
    let worker = store(worker_dir.path());
    let trainer = store(run.path());
    // The worker's file exists once it writes; the trainer adopts it at
    // once, with nothing reported durable.
    let first = worker.write(Some("g"), &[b"turn-one"]).unwrap();
    let name = worker.names(&[first[0].0]).unwrap().remove(0);
    let path = worker_dir.path().join(segment_file(&name));
    let file = trainer.adopt(&path, 0).unwrap();
    // Adopting it again, or the trainer's own file sent back, is a no-op.
    assert_eq!(trainer.adopt(&path, 0).unwrap(), file);
    let own = trainer.write(Some("t"), &[b"own"]).unwrap();
    let own_name = trainer.names(&[own[0].0]).unwrap().remove(0);
    let own_path = run.path().join(segment_file(&own_name));
    assert_eq!(trainer.adopt(&own_path, 0).unwrap(), own[0].0);
    // More turns arrive with no sync and no report; a delivery names them,
    // and the trainer reads them at once.
    let second = worker.write(Some("g"), &[b"turn-two"]).unwrap();
    let local = |r: Ref| (file, r.1, r.2);
    assert_eq!(
        trainer.read(&[local(second[0])]).unwrap(),
        vec![b"turn-two".to_vec()]
    );
    assert!(trainer.read(&[(file, 0, 1000)]).is_err());
    trainer
        .commit(
            vec![head(
                "x",
                "g",
                vec![local(first[0]), local(second[0])],
                vec![],
            )],
            &[],
            b"{}",
            &[],
            &[],
            &no_pins(),
        )
        .unwrap();
    let restored = store(run.path()).restore().unwrap().unwrap();
    assert_eq!(
        trainer.read(&restored.spans).unwrap(),
        vec![b"turn-one".to_vec(), b"turn-two".to_vec()]
    );
    // A reference past the file's end is still refused.
    let past = (file, 0, 1000);
    assert!(
        trainer
            .commit(
                vec![head("y", "g", vec![past], vec![])],
                &["x".into()],
                b"{}",
                &[],
                &[],
                &no_pins()
            )
            .is_err()
    );
}

#[test]
fn images_stay_while_a_head_or_the_state_names_them() {
    let dir = tempfile::tempdir().unwrap();
    let s = store(dir.path());
    let meta = s.write(Some("g"), &[b"m"]).unwrap();
    let (a, b, c) = ([1u8; 32], [2u8; 32], [3u8; 32]);
    let mut h = head("x", "g", meta.clone(), vec![]);
    h.images = vec![a];
    s.commit(vec![h], &[], b"{}", &[], &[c], &no_pins())
        .unwrap();
    assert_eq!(s.live_images(), vec![a, c]);
    // Rewritten with only a new image in memory: the committed one stays.
    let mut h = head("x", "g", meta.clone(), vec![]);
    h.fields = b"{\"step\":2}".to_vec();
    h.images = vec![b];
    s.commit(vec![h], &[], b"{}", &[], &[], &no_pins()).unwrap();
    assert_eq!(s.live_images(), vec![a, b]);
    // Kept, then restored: the images come back with the heads.
    s.commit(vec![], &["x".into()], b"{}", &[], &[c], &no_pins())
        .unwrap();
    drop(s);
    let s = store(dir.path());
    s.restore().unwrap();
    assert_eq!(s.live_images(), vec![a, b, c]);
    // The rollout leaves: only the state's image is live.
    s.commit(vec![], &[], b"{}", &[], &[c], &no_pins()).unwrap();
    assert_eq!(s.live_images(), vec![c]);
    assert_eq!(
        digest_hex(&digest_from_hex(&digest_hex(&a)).unwrap()),
        digest_hex(&a)
    );
}

#[test]
fn a_file_adopted_while_a_commit_runs_survives_its_collection() {
    let worker_dir = tempfile::tempdir().unwrap();
    let run = tempfile::tempdir().unwrap();
    let worker = store(worker_dir.path());
    let trainer = std::sync::Arc::new(store(run.path()));
    let meta = trainer.write(Some("g"), &[b"m"]).unwrap();
    // A worker's file adopted after a commit started (so not in its pins):
    // the commit's collection must spare it.
    let r = worker.write(Some("w"), &[b"turn"]).unwrap();
    let name = worker.names(&[r[0].0]).unwrap().remove(0);
    let path = worker_dir.path().join(segment_file(&name));
    let started = {
        let mut inner = trainer.inner.lock().unwrap();
        inner.tick += 1;
        inner.tick
    };
    trainer.adopt(&path, 0).unwrap();
    // A collection for a commit that started before the adoption spares it.
    let deleted = trainer.collect_before(&no_pins(), started).unwrap();
    assert!(!deleted.contains(&name));
    assert!(segments(run.path()).contains(&name));
    // A later collection, with nothing naming or pinning it, deletes it.
    trainer
        .commit(
            vec![head("x", "g", meta, vec![])],
            &[],
            b"{}",
            &[],
            &[],
            &no_pins(),
        )
        .unwrap();
    assert!(!segments(run.path()).contains(&name));
}

#[test]
fn a_sync_never_covers_a_write_still_in_flight() {
    let dir = tempfile::tempdir().unwrap();
    let s = std::sync::Arc::new(store(dir.path()));
    // Two reservations on one key; the second finishes first.
    let (file, first, a) = s.reserve(Some("g"), 100).unwrap();
    let (_, handle, b) = s.reserve(Some("g"), 100).unwrap();
    assert_eq!((a, b), (0, 100));
    handle.write_all_at(&[1u8; 100], b).unwrap();
    s.complete(file, b);
    s.sync().unwrap();
    assert_eq!(s.inner.lock().unwrap().files[file as usize].durable, 0);
    // A commit naming the second write's bytes waits for the first to
    // finish, then syncs both.
    let finisher = {
        let s = s.clone();
        std::thread::spawn(move || {
            std::thread::sleep(std::time::Duration::from_millis(100));
            first.write_all_at(&[2u8; 100], a).unwrap();
            s.complete(file, a);
        })
    };
    s.commit(
        vec![head("x", "g", vec![(file, 100, 100)], vec![])],
        &[],
        b"{}",
        &[],
        &[],
        &no_pins(),
    )
    .unwrap();
    finisher.join().unwrap();
    assert!(s.inner.lock().unwrap().files[file as usize].durable >= 200);
    assert_eq!(s.read(&[(file, 0, 100)]).unwrap(), vec![vec![2u8; 100]]);
}

#[test]
fn a_different_file_with_matching_ends_is_refused() {
    let a = tempfile::tempdir().unwrap();
    let b = tempfile::tempdir().unwrap();
    let name = format::new_name();
    let mut x = vec![0u8; 3 * 4096];
    let path_a = a.path().join(segment_file(&name));
    fs::write(&path_a, &x).unwrap();
    x[5000] = 1;
    let path_b = b.path().join(segment_file(&name));
    fs::write(&path_b, &x).unwrap();
    let s = store(b.path());
    assert!(s.adopt(&path_a, 0).is_err());
}

#[test]
fn a_head_naming_a_missing_file_is_refused() {
    let dir = tempfile::tempdir().unwrap();
    let s = store(dir.path());
    let meta = s.write(Some("g"), &[b"m"]).unwrap();
    // A file known by name only (never written, adopted or registered here).
    let ghost = s.intern(&[format::new_name()]).unwrap()[0];
    let mut h = head("x", "g", meta, vec![]);
    h.files = vec![ghost];
    let error = s
        .commit(vec![h], &[], b"{}", &[], &[], &no_pins())
        .unwrap_err();
    assert!(error.to_string().contains("missing file"));
    assert!(s.restore().unwrap().is_none());
}

#[test]
fn a_file_adopted_while_pins_are_computed_survives_the_commit() {
    let worker_dir = tempfile::tempdir().unwrap();
    let run = tempfile::tempdir().unwrap();
    let worker = store(worker_dir.path());
    let trainer = store(run.path());
    let meta = trainer.write(Some("g"), &[b"m"]).unwrap();
    let r = worker.write(Some("w"), &[b"turn"]).unwrap();
    let name = worker.names(&[r[0].0]).unwrap().remove(0);
    let path = worker_dir.path().join(segment_file(&name));
    // The save takes its tick, then computes pins (none), and meanwhile a
    // snapshot adopts the worker's file.
    let since = trainer.begin();
    let pins = no_pins();
    trainer.adopt(&path, 0).unwrap();
    trainer
        .commit_since(
            vec![head("x", "g", meta.clone(), vec![])],
            &[],
            b"{}",
            &[],
            &[],
            &pins,
            Some(since),
        )
        .unwrap();
    assert!(segments(run.path()).contains(&name));
    // Without the tick, the same commit would have collected it.
    trainer
        .commit(
            vec![head("x", "g", meta, vec![])],
            &[],
            b"{}",
            &[],
            &[],
            &no_pins(),
        )
        .unwrap();
    assert!(!segments(run.path()).contains(&name));
}

#[test]
fn a_file_another_store_object_wrote_here_reads_and_commits() {
    let dir = tempfile::tempdir().unwrap();
    let first = store(dir.path());
    let r = first.write(Some("g"), &[b"from the first"]).unwrap();
    let name = first.names(&[r[0].0]).unwrap().remove(0);
    // A second store object on the same directory, given only the name.
    let second = store(dir.path());
    let file = second.intern(&[name]).unwrap()[0];
    let local = (file, r[0].1, r[0].2);
    assert_eq!(
        second.read(&[local]).unwrap(),
        vec![b"from the first".to_vec()]
    );
    second
        .commit(
            vec![head("x", "g", vec![local], vec![])],
            &[],
            b"{}",
            &[],
            &[],
            &no_pins(),
        )
        .unwrap();
    // A name not in the directory stays an error.
    let ghost = second.intern(&[format::new_name()]).unwrap()[0];
    assert!(second.read(&[(ghost, 0, 1)]).is_err());
}

#[test]
fn a_collected_file_is_not_taken_back_for_another_stores() {
    let dir = tempfile::tempdir().unwrap();
    let s = store(dir.path());
    let r = s.write(Some("g"), &[b"old"]).unwrap();
    s.close_key(Some("g"));
    let name = s.names(&[r[0].0]).unwrap().remove(0);
    s.collect(&no_pins()).unwrap();
    // The file is gone; even were it still on disk, a read or a head naming
    // it does not bring it back.
    fs::write(dir.path().join(segment_file(&name)), b"old").unwrap();
    assert!(s.read(&r).is_err());
    let meta = s.write(Some("m"), &[b"m"]).unwrap();
    let mut h = head("x", "m", meta, vec![]);
    h.files = vec![r[0].0];
    assert!(s.commit(vec![h], &[], b"{}", &[], &[], &no_pins()).is_err());
}

#[test]
fn a_commit_counts_adopted_content_apart_from_its_own_writes() {
    let worker_dir = tempfile::tempdir().unwrap();
    let run = tempfile::tempdir().unwrap();
    let worker = store(worker_dir.path());
    let trainer = store(run.path());
    let turn = vec![7u8; 4096];
    let refs = worker.write(Some("g"), &[&turn]).unwrap();
    let name = worker.names(&[refs[0].0]).unwrap().remove(0);
    let file = trainer
        .adopt(&worker_dir.path().join(segment_file(&name)), 0)
        .unwrap();
    let meta = trainer.write(Some("t"), &[b"meta"]).unwrap();
    let mut h = head("x", "t", meta, vec![]);
    h.files = vec![file];
    let stats = trainer
        .commit(vec![h], &[], b"{}", &[(file, 0, 4096)], &[], &no_pins())
        .unwrap();
    assert_eq!(stats.adopted_bytes, 4096);
    // Its own: the metadata, the head and the index.
    assert!(stats.written_bytes >= 4 + stats.index_bytes);
    assert!(stats.written_bytes < 4096);
}

#[test]
fn flushing_adopted_files_writes_back_new_bytes_once_and_yields_to_commits() {
    let worker_dir = tempfile::tempdir().unwrap();
    let run = tempfile::tempdir().unwrap();
    let worker = store(worker_dir.path());
    let trainer = store(run.path());
    let refs = worker.write(Some("g"), &[&[1u8; 1000]]).unwrap();
    let name = worker.names(&[refs[0].0]).unwrap().remove(0);
    let path = worker_dir.path().join(segment_file(&name));
    let file = trainer.adopt(&path, 0).unwrap();
    assert_eq!(trainer.flush_adopted().unwrap(), (1, 1000));
    // Nothing new: nothing to write back.
    assert_eq!(trainer.flush_adopted().unwrap(), (0, 0));
    worker.write(Some("g"), &[&[2u8; 500]]).unwrap();
    // A commit in progress: the flush leaves the file to it.
    trainer
        .committing
        .store(true, std::sync::atomic::Ordering::Release);
    assert_eq!(trainer.flush_adopted().unwrap(), (0, 0));
    trainer
        .committing
        .store(false, std::sync::atomic::Ordering::Release);
    assert_eq!(trainer.flush_adopted().unwrap(), (1, 500));
    // Durability is still the commit's: the bytes flushed are not durable
    // until a commit names and syncs them.
    assert_eq!(
        trainer.inner.lock().unwrap().files[file as usize].durable,
        0
    );
    let meta = trainer.write(Some("t"), &[b"m"]).unwrap();
    let mut h = head("x", "t", meta, vec![]);
    h.files = vec![file];
    trainer
        .commit(vec![h], &[], b"{}", &[(file, 0, 1500)], &[], &no_pins())
        .unwrap();
    assert!(trainer.inner.lock().unwrap().files[file as usize].durable >= 1500);
    // A collected file is not flushed (nor brought back).
    trainer
        .commit(vec![], &[], b"{}", &[], &[], &no_pins())
        .unwrap();
    worker.write(Some("g"), &[&[3u8; 10]]).unwrap();
    assert_eq!(trainer.flush_adopted().unwrap(), (0, 0));
}

#[test]
fn arrays_named_only_through_metadata_are_committed_durable() {
    let worker_dir = tempfile::tempdir().unwrap();
    let run = tempfile::tempdir().unwrap();
    let worker = store(worker_dir.path());
    let trainer = store(run.path());
    // The worker's arrays and the span metadata naming them are in files of
    // their own; the trainer adopted the array file with nothing durable.
    let arrays = worker.write(Some("arrays"), &[b"token-ids"]).unwrap();
    let meta = worker.write(Some("meta"), &[b"{\"tokens\":...}"]).unwrap();
    let names = worker.names(&[arrays[0].0, meta[0].0]).unwrap();
    let array_file = trainer
        .adopt(&worker_dir.path().join(segment_file(&names[0])), 0)
        .unwrap();
    let meta_file = trainer
        .adopt(&worker_dir.path().join(segment_file(&names[1])), 0)
        .unwrap();
    let mut h = head("x", "g", vec![(meta_file, meta[0].1, meta[0].2)], vec![]);
    h.arrays = vec![(array_file, arrays[0].1, arrays[0].2)];
    trainer
        .commit(vec![h], &[], b"{}", &[], &[], &no_pins())
        .unwrap();
    // The index names the array file to the array's end.
    let reopened = store(run.path());
    let restored = reopened.restore().unwrap().unwrap();
    let local = reopened.intern(&[names[0].clone()]).unwrap()[0];
    assert!(restored.files.contains(&local));
    assert!(
        reopened.inner.lock().unwrap().files[local as usize].committed >= arrays[0].1 + arrays[0].2
    );
    assert_eq!(
        reopened.read(&[(local, arrays[0].1, arrays[0].2)]).unwrap(),
        vec![b"token-ids".to_vec()]
    );
    // An array past what the file holds is refused.
    let mut bad = head("y", "g", vec![], vec![]);
    bad.arrays = vec![(array_file, 0, 1000)];
    assert!(
        trainer
            .commit(vec![bad], &["x".to_owned()], b"{}", &[], &[], &no_pins())
            .is_err()
    );
}

#[test]
fn a_copy_made_before_a_restart_keeps_copying_what_follows() {
    let worker_dir = tempfile::tempdir().unwrap();
    let run = tempfile::tempdir().unwrap();
    let name = format::new_name();
    let source = worker_dir.path().join(segment_file(&name));
    fs::write(&source, b"first-").unwrap();
    // A copy across file systems, made by a store before a restart: the
    // source's first bytes under the same name, another inode.
    fs::write(run.path().join(segment_file(&name)), b"first-").unwrap();
    let mut appended = fs::OpenOptions::new().append(true).open(&source).unwrap();
    appended.write_all(b"second").unwrap();
    drop(appended);
    let trainer = store(run.path());
    let file = trainer.adopt(&source, 6).unwrap();
    // The worker reports more bytes durable: they are copied, not assumed.
    trainer.adopt(&source, 12).unwrap();
    assert_eq!(
        fs::read(run.path().join(segment_file(&name))).unwrap(),
        b"first-second"
    );
    assert_eq!(
        trainer.read(&[(file, 6, 6)]).unwrap(),
        vec![b"second".to_vec()]
    );
    // A file that is not a copy of the source's start is refused.
    let other = format::new_name();
    let other_source = worker_dir.path().join(segment_file(&other));
    fs::write(&other_source, b"abcdef").unwrap();
    fs::write(run.path().join(segment_file(&other)), b"abX").unwrap();
    assert!(trainer.adopt(&other_source, 6).is_err());
}

#[test]
fn a_restore_waits_for_a_running_commit() {
    let dir = tempfile::tempdir().unwrap();
    let s = Arc::new(store(dir.path()));
    s.commit(vec![], &[], b"{}", &[], &[], &no_pins()).unwrap();
    let held = s.commit.lock().unwrap();
    let restorer = {
        let s = Arc::clone(&s);
        std::thread::spawn(move || s.restore().unwrap().is_some())
    };
    std::thread::sleep(std::time::Duration::from_millis(100));
    assert!(!restorer.is_finished());
    drop(held);
    assert!(restorer.join().unwrap());
}

#[test]
fn a_collection_waits_for_a_running_commit() {
    let dir = tempfile::tempdir().unwrap();
    let s = Arc::new(store(dir.path()));
    let blob = s.write(Some("g"), &[b"span"]).unwrap();
    s.close_key(Some("g"));
    // While a commit holds its lock, a public collection waits for it.
    let held = s.commit.lock().unwrap();
    let collector = {
        let s = Arc::clone(&s);
        std::thread::spawn(move || s.collect(&HashSet::new()).unwrap())
    };
    std::thread::sleep(std::time::Duration::from_millis(100));
    assert!(!collector.is_finished());
    drop(held);
    collector.join().unwrap();
    // Nothing named the blob, so the collection took it once it ran.
    assert!(s.read(&blob).is_err());
}

#[test]
fn a_write_finishing_after_a_collections_pins_survives_it() {
    let dir = tempfile::tempdir().unwrap();
    let s = store(dir.path());
    // A write reserved before the pins were taken finishes after, and its
    // key closes: the collection's pins could not name it.
    let (file, handle, start) = s.reserve(Some("g"), 4).unwrap();
    let since = s.begin();
    handle.write_all_at(b"span", start).unwrap();
    s.complete(file, start);
    s.close_key(Some("g"));
    assert!(s.collect_since(&no_pins(), since).unwrap().is_empty());
    assert_eq!(s.read(&[(file, start, 4)]).unwrap(), vec![b"span".to_vec()]);
}

#[test]
fn adopting_its_own_file_leaves_it_this_stores() {
    let dir = tempfile::tempdir().unwrap();
    let s = store(dir.path());
    let blob = s.write(Some("g"), &[b"span"]).unwrap();
    let name = s.names(&[blob[0].0]).unwrap().remove(0);
    let file = s.adopt(&dir.path().join(segment_file(&name)), 0).unwrap();
    assert_eq!(file, blob[0].0);
    assert!(!s.inner.lock().unwrap().files[file as usize].adopted);
}

#[test]
fn a_write_returns_once_every_earlier_write_to_its_file_has() {
    let dir = tempfile::tempdir().unwrap();
    let s = Arc::new(store(dir.path()));
    // An earlier write to the key's file is still in flight.
    let (file, handle, start) = s.reserve(Some("g"), 4).unwrap();
    let later = {
        let s = Arc::clone(&s);
        std::thread::spawn(move || s.write(Some("g"), &[b"later"]).unwrap())
    };
    std::thread::sleep(std::time::Duration::from_millis(100));
    // Its references would name a prefix with a hole: it waits.
    assert!(!later.is_finished());
    handle.write_all_at(b"span", start).unwrap();
    s.complete(file, start);
    let refs = later.join().unwrap();
    assert_eq!(refs[0].0, file);
    assert_eq!(s.inner.lock().unwrap().files[file as usize].written, 4 + 5);
}

#[test]
fn a_restored_copy_adopted_again_keeps_copying_what_follows() {
    let worker_dir = tempfile::tempdir().unwrap();
    let run = tempfile::tempdir().unwrap();
    let name = format::new_name();
    let source = worker_dir.path().join(segment_file(&name));
    fs::write(&source, b"first-").unwrap();
    // A copy across file systems (another inode), committed.
    fs::write(run.path().join(segment_file(&name)), b"first-").unwrap();
    let trainer = store(run.path());
    let file = trainer.adopt(&source, 6).unwrap();
    trainer
        .commit(
            vec![head("x", "g", vec![(file, 0, 6)], vec![])],
            &[],
            b"{}",
            &[],
            &[],
            &no_pins(),
        )
        .unwrap();
    drop(trainer);
    // Restored, then the worker appends and the trainer adopts it again.
    let trainer = store(run.path());
    trainer.restore().unwrap().unwrap();
    let mut appended = fs::OpenOptions::new().append(true).open(&source).unwrap();
    appended.write_all(b"second").unwrap();
    drop(appended);
    let file = trainer.adopt(&source, 6).unwrap();
    trainer.adopt(&source, 12).unwrap();
    assert_eq!(
        fs::read(run.path().join(segment_file(&name))).unwrap(),
        b"first-second"
    );
    assert_eq!(
        trainer.read(&[(file, 6, 6)]).unwrap(),
        vec![b"second".to_vec()]
    );
}

#[test]
fn a_sync_overlapping_a_collection_leaves_a_readopted_file_alone() {
    let worker_dir = tempfile::tempdir().unwrap();
    let run = tempfile::tempdir().unwrap();
    let worker = store(worker_dir.path());
    let r = worker.write(Some("g"), &[b"turn-one"]).unwrap();
    let name = worker.names(&[r[0].0]).unwrap().remove(0);
    let path = worker_dir.path().join(segment_file(&name));
    let trainer = store(run.path());
    let file = trainer.adopt(&path, 0).unwrap();
    // Read past what it has seen: written, not yet durable.
    trainer.read(&[(file, r[0].1, r[0].2)]).unwrap();
    // A sync takes it; a collection deletes it and it is adopted again
    // before the sync records its result.
    let pending = trainer.sync_pending();
    assert_eq!(pending.len(), 1);
    let since = trainer.begin();
    assert_eq!(
        trainer.collect_since(&no_pins(), since).unwrap(),
        vec![name.clone()]
    );
    let again = trainer.adopt(&path, 0).unwrap();
    assert_eq!(again, file);
    trainer.synced(pending);
    let inner = trainer.inner.lock().unwrap();
    assert_eq!(inner.files[file as usize].durable, 0);
}
