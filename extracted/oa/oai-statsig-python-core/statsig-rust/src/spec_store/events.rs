//! Run callbacks outside the store locks so a subscriber can publish an update.
//!
//! The first V3 initialization announces the current snapshot if complete.
//! Until that announcement finishes, keep only the latest pending complete
//! snapshot to bound memory. Subsequent complete updates go directly to
//! subscribers. Track SDK controls separately because partial updates can
//! change them.

use super::{
    SdkEvent, SdkEventEmitter, SpecStore, SpecStoreData, SpecUpdateNotification, SpecsResponseFull,
};
use std::{collections::HashMap, sync::Arc};

#[derive(Clone, Copy)]
pub(super) enum SpecUpdateOrigin {
    Response { is_delta: bool },
    BlobRepair,
}

impl SpecUpdateOrigin {
    pub(super) fn is_delta(self) -> bool {
        !matches!(self, Self::Response { is_delta: false })
    }
}

#[derive(Default, PartialEq, Eq)]
enum MmapAnnouncement {
    #[default]
    Inactive,
    BeforeInitialize,
    Announcing,
}

#[derive(Default)]
pub(super) struct PendingSpecEvents {
    mmap_announcement: MmapAnnouncement,
    emitting: bool,
    latest_complete: Option<SpecUpdateNotification>,
    latest_controls: Option<Arc<SpecsResponseFull>>,
    had_controls: bool,
}

impl PendingSpecEvents {
    pub(super) fn stage_mmap_bootstrap(&mut self, data: &SpecStoreData) {
        self.mmap_announcement = MmapAnnouncement::BeforeInitialize;
        self.stage_controls(&data.snapshot, false);
    }

    // Called under the store's writer lock. While startup callbacks run, keep only the
    // latest complete public event. Partial snapshots can still update SDK controls.
    pub(super) fn stage(
        &mut self,
        notification: &SpecUpdateNotification,
        update: SpecUpdateOrigin,
        complete: bool,
    ) -> bool {
        if let SpecUpdateOrigin::Response { is_delta } = update {
            self.stage_controls(&notification.values, is_delta);
        }
        let defer_public_event = complete && self.mmap_announcement != MmapAnnouncement::Inactive;
        if defer_public_event {
            self.latest_complete = Some(notification.clone());
        }
        defer_public_event
    }

    pub(super) fn stage_controls(&mut self, values: &Arc<SpecsResponseFull>, is_delta: bool) {
        if values.sdk_configs.is_none() && (is_delta || !self.had_controls) {
            return;
        }
        self.had_controls = values
            .sdk_configs
            .as_ref()
            .is_some_and(|configs| !configs.is_empty());
        self.latest_controls = Some(Arc::clone(values));
    }
}

impl SpecUpdateNotification {
    pub(super) fn emit(&self, emitter: &SdkEventEmitter) {
        emitter.emit(SdkEvent::SpecsUpdated {
            source: &self.source,
            source_api: &self.source_api,
            values: &self.values,
        });
    }
}

impl SpecStore {
    // A caller can publish through the store, then register listeners before initialize.
    // Announce the current complete snapshot once, even if an earlier update was delivered.
    pub(crate) fn announce_mmap_bootstrap(&self) {
        if self.pending_events.lock().mmap_announcement != MmapAnnouncement::BeforeInitialize {
            return;
        }
        {
            let _update = self.update_lock.lock();
            let mut events = self.pending_events.lock();
            if events.mmap_announcement != MmapAnnouncement::BeforeInitialize {
                return;
            }
            events.mmap_announcement = MmapAnnouncement::Announcing;
            let data = self.load_data();
            if data.blob_repair.is_none() {
                events.latest_complete = Some(SpecUpdateNotification {
                    source: data.source.clone(),
                    source_api: data.source_api.clone(),
                    values: Arc::clone(&data.snapshot),
                });
            }
        }
        self.emit_pending_events();
    }

    // Subscribers can reenter the SDK or block while another publication commits.
    // Each round delivers at most one complete snapshot, then the latest controls.
    // Ordinary public events go directly to subscribers.
    pub(super) fn emit_pending_events(&self) {
        let mut events = self.pending_events.lock();
        if events.emitting {
            return;
        }
        events.emitting = true;
        let reset = scopeguard::guard((), |_| self.pending_events.lock().emitting = false);
        loop {
            if let Some(complete) = events.latest_complete.take() {
                drop(events);
                complete.emit(&self.event_emitter);
                events = self.pending_events.lock();
            }
            if let Some(values) = events.latest_controls.take() {
                drop(events);
                self.event_emitter
                    .emit(SdkEvent::InternalSdkConfigsUpdated {
                        sdk_configs: values.sdk_configs.as_ref().unwrap_or(&HashMap::new()),
                    });
                events = self.pending_events.lock();
            }
            if events.latest_complete.is_none() && events.latest_controls.is_none() {
                if events.mmap_announcement == MmapAnnouncement::Announcing {
                    events.mmap_announcement = MmapAnnouncement::Inactive;
                }
                events.emitting = false;
                scopeguard::ScopeGuard::into_inner(reset);
                return;
            }
        }
    }
}
