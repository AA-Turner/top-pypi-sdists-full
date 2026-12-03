use std::collections::HashMap;
use std::sync::Arc;

use arc_swap::ArcSwap;

use crate::id_lists_adapter::{IdListManifest, membership_client::MembershipRevision};

#[derive(Clone, Eq, PartialEq)]
pub(crate) enum ObservedList {
    Local,
    Remote(Option<Arc<MembershipRevision>>),
}

#[derive(Default)]
pub(crate) struct RemoteIdListRevisions {
    lists: ArcSwap<HashMap<String, ObservedList>>,
}

impl RemoteIdListRevisions {
    pub(super) fn expire(&self) {
        let mut next = (**self.lists.load()).clone();
        for list in next.values_mut() {
            if let ObservedList::Remote(revision) = list {
                *revision = None;
            }
        }
        self.lists.store(Arc::new(next));
    }

    pub(super) fn get(&self, list: &str) -> Option<ObservedList> {
        self.lists.load().get(list).cloned()
    }

    /// Preserve a list's Arc while its revision matches. Removing and re-adding
    /// a list gives it a new Arc, so earlier answers cannot be reused.
    pub(super) fn update(&self, manifest: &IdListManifest) {
        let current = self.lists.load();
        let mut next = HashMap::with_capacity(manifest.len());
        for (name, row) in manifest {
            let observed = if row.is_remote() {
                let revision = row.metadata.file_version().membership_revision().map(|r| {
                    match current.get(name) {
                        Some(ObservedList::Remote(Some(old))) if **old == r => Arc::clone(old),
                        _ => Arc::new(r),
                    }
                });
                ObservedList::Remote(revision)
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
