use std::collections::HashMap;
use std::sync::Arc;

use arc_swap::ArcSwap;

use crate::id_lists_adapter::{IdListManifest, membership_client::MembershipRevision};

#[derive(Clone, Eq, PartialEq)]
pub(crate) enum ObservedList {
    Local,
    Remote(Arc<RemoteListIdentity>),
}

/// The Arc identifies one uninterrupted remote-list file version, including
/// files without a verifiable revision. Keep the advertised file metadata even
/// when fileID is absent: timestamp/size changes still invalidate saved answers.
/// Only the optional verified revision permits reuse by later getters.
#[derive(Clone, Eq, PartialEq)]
pub(crate) struct RemoteListIdentity {
    pub(crate) revision: Option<MembershipRevision>,
    file_id: Option<String>,
    creation_time: i64,
    size: u64,
}

#[derive(Default)]
pub(crate) struct RemoteIdListRevisions {
    lists: ArcSwap<HashMap<String, ObservedList>>,
}

impl RemoteIdListRevisions {
    pub(super) fn snapshot(&self) -> Arc<HashMap<String, ObservedList>> {
        self.lists.load_full()
    }

    pub(super) fn expire(&self) {
        let mut next = (**self.lists.load()).clone();
        for list in next.values_mut() {
            if let ObservedList::Remote(identity) = list {
                *identity = Arc::new(RemoteListIdentity {
                    revision: None,
                    ..identity.as_ref().clone()
                });
            }
        }
        self.lists.store(Arc::new(next));
    }

    pub(super) fn get(&self, list: &str) -> Option<ObservedList> {
        self.lists.load().get(list).cloned()
    }

    /// Preserve identity across unchanged polls, even without a fileID. Removal,
    /// mode changes, expiry, and file metadata changes break that identity.
    pub(super) fn update(&self, manifest: &IdListManifest) {
        let current = self.lists.load();
        let mut next = HashMap::with_capacity(manifest.len());
        for (name, row) in manifest {
            let observed = if row.is_remote() {
                let revision = row.metadata.file_version().membership_revision();
                let identity = match current.get(name) {
                    Some(ObservedList::Remote(old))
                        if old.revision == revision
                            && old.file_id == row.metadata.file_id
                            && old.creation_time == row.metadata.creation_time
                            && old.size == row.metadata.size =>
                    {
                        Arc::clone(old)
                    }
                    _ => Arc::new(RemoteListIdentity {
                        revision,
                        file_id: row.metadata.file_id.clone(),
                        creation_time: row.metadata.creation_time,
                        size: row.metadata.size,
                    }),
                };
                ObservedList::Remote(identity)
            } else {
                ObservedList::Local
            };
            next.insert(name.clone(), observed);
        }
        if **current != next {
            self.lists.store(Arc::new(next));
        }
    }
}
