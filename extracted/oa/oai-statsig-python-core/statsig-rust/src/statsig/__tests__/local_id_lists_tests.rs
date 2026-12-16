use super::*;
use crate::id_lists_adapter::{IdList, IdListMetadata};

#[test]
fn timed_out_local_revision_stays_missing_only_for_the_current_getter() {
    let list = IdList {
        metadata: IdListMetadata {
            name: "members".into(),
            url: "http://localhost/file".into(),
            file_id: Some("file".into()),
            size: 10,
            creation_time: 1,
        },
        ids: Arc::new(Default::default()),
    };
    let wait = LocalIdListWait {
        remaining: Duration::ZERO,
        timed_out: [(
            "members".into(),
            list.metadata.file_version().membership_revision(),
        )]
        .into(),
    };
    let mut data = SpecStoreData::default();
    data.id_lists = Arc::new([("members".into(), list.clone())].into());
    let data = Arc::new(data);
    assert!(
        !wait
            .retain_timeouts(data.clone())
            .id_lists
            .contains_key("members")
    );
    assert!(data.id_lists.contains_key("members"));
    assert!(Arc::ptr_eq(
        &data,
        &LocalIdListWait::default().retain_timeouts(data.clone())
    ));

    let mut changed = data.as_ref().clone();
    let mut next = list;
    next.metadata.size += 1;
    changed.id_lists = Arc::new([("members".into(), next)].into());
    let changed = Arc::new(changed);
    assert!(Arc::ptr_eq(
        &changed,
        &wait.retain_timeouts(changed.clone())
    ));
}
