use super::{merge_unit_patch, paths, CodeUnitChange, CodeUnitRegistry, UnitWrite};
use crate::checksum::ChecksumMode;
use crate::error::{Result, ValidationSnafu};
use crate::generated::types::CodeUnit;
use crate::migration::{extract_version, CURRENT_SCHEMA_VERSION, SCHEMA_VERSION_FIELD};
use serde_json::{Map, Value};

const TARGET: &[&str] = &["target"];
const CONVERTED: &[&str] = &["files", "converted"];
const RECEIPT: &[&str] = &["extensions", "snowconvert", "publishedArtifact"];
const TRIGGER: &[&str] = &["extensions", "triggerMetadata"];

/// Whether to clear the unit's current conversion claim.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, serde::Deserialize)]
#[serde(rename_all = "camelCase")]
pub enum TargetEdit {
    #[default]
    Keep,
    /// Remove `target`, `files.converted` and `extensions.snowconvert.publishedArtifact`.
    /// Does not delete files or remove signatures, parts, status, or history.
    Clear,
}

/// Exact edit of the owned `extensions.triggerMetadata` value.
#[derive(Debug, Clone, Default, serde::Deserialize)]
#[serde(
    tag = "action",
    content = "value",
    rename_all = "camelCase",
    deny_unknown_fields
)]
pub enum TriggerMetadataEdit {
    /// Apply the ordinary merge to any supplied trigger metadata.
    #[default]
    Keep,
    Remove,
    /// Use this object as-is, without retaining keys from old metadata.
    Replace(Map<String, Value>),
}

/// One row in [`CodeUnitRegistry::upsert_batch_edits`]. Both edits are optional.
#[derive(Debug, Clone, Default)]
pub struct UnitEdit {
    /// A JSON object with only the fields to write. Objects merge, arrays replace,
    /// and omitted fields stay as-is. `null` is a value, not a removal request.
    /// The registry fills in an absent or null `id`.
    pub patch: Map<String, Value>,
    pub checksum_mode: ChecksumMode,
    pub target: TargetEdit,
    pub trigger_metadata: TriggerMetadataEdit,
}

impl UnitEdit {
    pub(super) fn id(&self) -> Option<&str> {
        self.patch.get("id").and_then(Value::as_str)
    }

    pub(super) fn assign_id(&mut self) -> Result<String> {
        match self.patch.get("id") {
            Some(Value::String(id)) => Ok(id.clone()),
            None | Some(Value::Null) => {
                let id = crate::generate_id();
                self.patch.insert("id".into(), Value::String(id.clone()));
                Ok(id)
            }
            Some(_) => invalid(super::UNKNOWN_ID, "id must be a string"),
        }
    }
}

impl TryFrom<UnitWrite> for UnitEdit {
    type Error = crate::Error;

    /// Serialize a whole typed unit, including its serialized defaults. Use a
    /// sparse `patch` directly if those defaults must not overwrite stored values.
    fn try_from(write: UnitWrite) -> Result<Self> {
        let Value::Object(patch) = serde_json::to_value(write.code_unit)? else {
            unreachable!("CodeUnit serializes as an object")
        };
        Ok(Self {
            patch,
            checksum_mode: write.checksum_mode,
            ..Self::default()
        })
    }
}

/// Shared input adapter for the C#, Python and Node bindings.
#[doc(hidden)]
#[derive(serde::Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct UnitEditInput {
    patch: Map<String, Value>,
    #[serde(default)]
    checksum_mode: Option<String>,
    #[serde(default)]
    target: TargetEdit,
    #[serde(default)]
    trigger_metadata: TriggerMetadataEdit,
}

impl TryFrom<UnitEditInput> for UnitEdit {
    type Error = crate::Error;

    fn try_from(input: UnitEditInput) -> Result<Self> {
        Ok(Self {
            patch: input.patch,
            checksum_mode: input
                .checksum_mode
                .as_deref()
                .map(str::parse)
                .transpose()?
                .unwrap_or_default(),
            target: input.target,
            trigger_metadata: input.trigger_metadata,
        })
    }
}

/// One raw baseline, the sparse patch applied to it, and the normalized typed
/// baseline used to distinguish lifecycle changes from inherited data.
pub(super) struct PreparedEdit<'a> {
    original: Option<String>,
    raw: Value,
    baseline: Value,
    target: TargetEdit,
    trigger: &'a TriggerMetadataEdit,
}

impl<'a> PreparedEdit<'a> {
    pub(super) fn prepare(
        registry: &CodeUnitRegistry,
        id: String,
        edit: &'a UnitEdit,
    ) -> Result<(CodeUnitChange, Self)> {
        let target = edit.target;
        let trigger = &edit.trigger_metadata;
        let original = registry.storage.read_raw(&id)?;
        let before = original
            .as_deref()
            .map(CodeUnitRegistry::parse_unit)
            .transpose()?;
        let current_version = Value::from(CURRENT_SCHEMA_VERSION);
        let supplied_version = edit.patch.get(SCHEMA_VERSION_FIELD);
        let mut patch = edit.patch.clone();
        let mut raw = match &original {
            Some(original) => {
                let before = before.as_ref().expect("read existing unit");
                if before.id.as_deref() != Some(id.as_str()) {
                    return invalid(&id, "stored ID does not match the write ID");
                }
                let raw = CodeUnitRegistry::parse_raw_json(original)?;
                if extract_version(&raw)? != CURRENT_SCHEMA_VERSION
                    || supplied_version.is_some_and(|version| version != &current_version)
                {
                    return invalid(
                        &id,
                        "schema version cannot change in an exact edit; migrate the row first",
                    );
                }
                // Preserve the raw version marker, including an unstamped v1 row.
                patch.remove(SCHEMA_VERSION_FIELD);
                raw
            }
            None => {
                if supplied_version.is_some_and(|version| version != &current_version) {
                    return invalid(&id, "a new unit must use the current schema version");
                }
                patch.insert(SCHEMA_VERSION_FIELD.into(), current_version);
                Value::Object(Map::new())
            }
        };
        let mut patch = Value::Object(patch);
        reject_claims(&id, &patch, target, trigger, true)?;
        check_clear_parents(&id, target, &raw, &patch)?;
        paths::normalize_value_paths(&mut patch);
        merge_unit_patch(&mut raw, &patch);
        if target == TargetEdit::Clear {
            for path in [TARGET, CONVERTED, RECEIPT] {
                remove(&mut raw, path);
            }
        }
        match trigger {
            TriggerMetadataEdit::Keep => (),
            TriggerMetadataEdit::Remove => remove(&mut raw, TRIGGER),
            TriggerMetadataEdit::Replace(metadata) => {
                let (key, parent) = TRIGGER.split_last().expect("edit paths are nonempty");
                let Some(owner) =
                    paths::ensure_path(&mut raw, parent).and_then(Value::as_object_mut)
                else {
                    return invalid(
                        &id,
                        "extensions must be an object to replace trigger metadata",
                    );
                };
                owner.insert((*key).into(), Value::Object(metadata.clone()));
            }
        }
        crate::validation::validate_postgres_source_write(&raw)?;
        let mut typed_view = raw.clone();
        paths::normalize_value_paths(&mut typed_view);
        let mut after: CodeUnit = serde_json::from_value(typed_view)?;
        let baseline = serde_json::to_value(&after)?;
        crate::checksum::apply_checksums(&mut after, &edit.checksum_mode, &registry.root)?;
        Ok((
            CodeUnitChange {
                id,
                before,
                after: Some(after),
            },
            Self {
                original,
                raw,
                baseline,
                target,
                trigger,
            },
        ))
    }

    pub(super) fn check(&self, id: &str, after: Option<&CodeUnit>) -> Result<Value> {
        let Some(after) = after else {
            return invalid(id, "a hook cannot delete an exact edit");
        };
        let typed = serde_json::to_value(after)?;
        if typed.get("id") != self.baseline.get("id")
            || typed.get(SCHEMA_VERSION_FIELD) != self.baseline.get(SCHEMA_VERSION_FIELD)
        {
            return invalid(
                id,
                "a hook cannot change the ID or schema version of an exact edit",
            );
        }
        reject_claims(id, &typed, self.target, self.trigger, false)?;
        check_clear_parents(id, self.target, &self.baseline, &typed)?;
        if self.target == TargetEdit::Clear {
            for parent in [parent(CONVERTED), parent(RECEIPT)] {
                if paths::navigate_path(&self.baseline, parent).is_some()
                    && paths::navigate_path(&typed, parent).is_none()
                {
                    return invalid(id, "a hook cannot remove a cleared field's parent");
                }
            }
        }
        Ok(typed)
    }

    pub(super) fn verify_original(&self, registry: &CodeUnitRegistry, id: &str) -> Result<()> {
        // The lock protects registry writers, not external edits to files.
        if registry.storage.read_raw(id)? != self.original {
            return invalid(id, "stored document changed during the exact edit");
        }
        Ok(())
    }

    pub(super) fn finish(mut self, change: &CodeUnitChange) -> Result<Value> {
        let typed = self.check(&change.id, change.after.as_ref())?;
        overlay_changes(&mut self.raw, &self.baseline, &typed);
        Ok(self.raw)
    }
}

fn invalid<T>(id: &str, message: &str) -> Result<T> {
    ValidationSnafu {
        message: format!("Exact edit for '{id}': {message}"),
    }
    .fail()
}

fn reject_claims(
    id: &str,
    value: &Value,
    target: TargetEdit,
    trigger: &TriggerMetadataEdit,
    patch: bool,
) -> Result<()> {
    if target == TargetEdit::Clear {
        for path in [TARGET, CONVERTED, RECEIPT] {
            if paths::navigate_path(value, path).is_some() {
                return invalid(
                    id,
                    &format!("cannot supply {} when clearing the target", path.join(".")),
                );
            }
        }
    }
    let found = paths::navigate_path(value, TRIGGER);
    let valid = match trigger {
        TriggerMetadataEdit::Keep => true,
        TriggerMetadataEdit::Replace(metadata) if !patch => {
            found.and_then(Value::as_object) == Some(metadata)
        }
        _ => found.is_none(),
    };
    if !valid {
        return invalid(id, "trigger metadata must agree with the explicit edit");
    }
    Ok(())
}

/// Do not replace an existing container of sibling fields when clearing an
/// owned key. An old non-object receipt owner is legal opaque data.
fn check_clear_parents(id: &str, target: TargetEdit, before: &Value, after: &Value) -> Result<()> {
    if target == TargetEdit::Clear {
        for parent in [parent(CONVERTED), parent(RECEIPT)] {
            if paths::navigate_path(before, parent).is_some_and(Value::is_object)
                && paths::navigate_path(after, parent).is_some_and(|v| !v.is_object())
            {
                return invalid(
                    id,
                    &format!(
                        "cannot replace {} with a non-object while clearing the target",
                        parent.join(".")
                    ),
                );
            }
        }
    }
    Ok(())
}

fn parent(path: &'static [&'static str]) -> &'static [&'static str] {
    path.split_last().expect("edit paths are nonempty").1
}

fn remove(value: &mut Value, path: &[&str]) {
    let (key, parent) = path.split_last().expect("edit paths are nonempty");
    if let Some(object) = paths::navigate_path_mut(value, parent).and_then(Value::as_object_mut) {
        object.remove(*key);
    }
}

/// Copy only typed changes back into the raw row. The caller's arrays already
/// replaced the stored arrays. Hooks update existing array entries in place
/// (for example, dependency flags in parts), which keeps opaque sibling keys.
pub(super) fn overlay_changes(raw: &mut Value, baseline: &Value, after: &Value) {
    if baseline == after {
        return;
    }
    match (raw, baseline, after) {
        (Value::Object(raw), Value::Object(baseline), Value::Object(after)) => {
            for key in baseline.keys().filter(|key| !after.contains_key(*key)) {
                raw.remove(key);
            }
            for (key, value) in after {
                match baseline.get(key) {
                    Some(old) if old == value => (),
                    Some(old) => {
                        overlay_changes(raw.entry(key.clone()).or_insert(Value::Null), old, value)
                    }
                    None => {
                        raw.insert(key.clone(), value.clone());
                    }
                }
            }
        }
        (Value::Array(raw), Value::Array(baseline), Value::Array(after))
            if raw.len() == baseline.len() && baseline.len() == after.len() =>
        {
            for ((raw, baseline), after) in raw.iter_mut().zip(baseline).zip(after) {
                overlay_changes(raw, baseline, after);
            }
        }
        (raw, _, after) => *raw = after.clone(),
    }
}
