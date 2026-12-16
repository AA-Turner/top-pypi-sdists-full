use super::evaluator_context::{EvaluatorContext, IdListResolution, MissingIdList};
use crate::hashing::{IdListFingerprintWidth, with_id_list_fingerprint};
use crate::statsig::remote_id_lists::ObservedList;

impl EvaluatorContext<'_> {
    pub(super) fn resolve_id_list_membership(
        &mut self,
        name: &str,
        id: &str,
        unit_id_type: Option<&str>,
    ) -> Option<bool> {
        let list = match self.id_list_resolver {
            IdListResolution::Callback(_) if self.is_probe => return None,
            IdListResolution::Callback(callback) => {
                return Some(with_id_list_fingerprint(
                    id,
                    IdListFingerprintWidth::Bits48,
                    |key| callback(name, key),
                ));
            }
            IdListResolution::MapLookup(lists) => lists.get(name),
        };
        if let Some(list) = list {
            self.id_list_access_recorder.record(name);
            return Some(with_id_list_fingerprint(
                id,
                IdListFingerprintWidth::Bits48,
                |key| list.ids.contains(key),
            ));
        }
        self.resolve_unloaded_id_list(name, id, unit_id_type)
    }

    #[cold]
    fn resolve_unloaded_id_list(
        &mut self,
        name: &str,
        id: &str,
        unit_id_type: Option<&str>,
    ) -> Option<bool> {
        let session = self.remote_id_lists.as_mut()?;
        let revision = match session.observed(name) {
            Some(ObservedList::Remote(revision)) => revision,
            Some(ObservedList::Local) => return None,
            None => {
                // Return the usual fallback, but don't persist it before we know the list mode.
                self.saw_unlisted_id_list = true;
                return None;
            }
        };
        self.id_list_access_recorder.record(name);
        let answer = unit_id_type
            .and_then(|kind| session.lookup(self.user, name, kind, id, revision.as_ref()));
        if self.missing_id_list == MissingIdList::Legacy && answer.is_none() {
            self.missing_id_list = MissingIdList::Required;
        }
        answer
    }
}
