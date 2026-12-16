use serde::Deserialize;
use serde_json::Value;

use crate::{CodeUnit, Error, ObjectType, PostgresTypeRef, SourceIdentity, SourceMetadata};

pub(crate) const IDENTITY_FIELD: &str = "identity";

#[derive(Clone, Copy)]
pub(super) enum PostgresSourceType {
    CatalogNamed,
    SchemaNamed,
    RelationLocal,
    Operator,
    Cast,
}

impl PostgresSourceType {
    pub(super) fn for_side(side: &Value) -> Option<Self> {
        Self::for_type(side.get("objectType")?.as_str()?.parse().ok()?)
    }

    pub(super) fn for_type(kind: ObjectType) -> Option<Self> {
        match kind {
            ObjectType::Extension | ObjectType::ForeignServer => Some(Self::CatalogNamed),
            ObjectType::ForeignTable | ObjectType::Collation => Some(Self::SchemaNamed),
            ObjectType::Rule => Some(Self::RelationLocal),
            ObjectType::Operator => Some(Self::Operator),
            ObjectType::Cast => Some(Self::Cast),
            _ => None,
        }
    }
}

impl SourceMetadata {
    /// Decode the typed source pair, if this is an operator or cast with a valid identity.
    /// On other object types, `identity` remains opaque in `extra`.
    pub fn postgres_identity(&self) -> Option<SourceIdentity> {
        let shape = PostgresSourceType::for_type(self.object_type?)?;
        check_type_pair(shape, self.extra.get(IDENTITY_FIELD)).ok()?
    }

    /// Set the wire identity from typed PostgreSQL operands or cast types.
    /// The registry checks that the pair matches this source object type on write.
    pub fn set_postgres_identity(&mut self, identity: SourceIdentity) {
        self.extra
            .insert(IDENTITY_FIELD.to_owned(), serde_json::json!(identity));
    }
}

fn is_postgres_pair_type(side: &Value) -> bool {
    matches!(
        PostgresSourceType::for_side(side),
        Some(PostgresSourceType::Operator | PostgresSourceType::Cast)
    )
}

/// A supplied typed pair replaces its predecessor. Legacy identities merge.
pub(crate) fn supplied_postgres_pair(base: &Value, patch: &Value) -> bool {
    let source = &patch["source"];
    source.get(IDENTITY_FIELD).is_some()
        && if source.get("objectType").is_some() {
            is_postgres_pair_type(source)
        } else {
            is_postgres_pair_type(&base["source"])
        }
}

pub(crate) fn atomic_postgres_identity_projection(
    value: &Value,
    field: &str,
) -> Option<&'static str> {
    const IDENTITY_PATH: &str = "source.identity";
    let child = field.strip_prefix(IDENTITY_PATH)?.strip_prefix('.')?;
    if child.is_empty() {
        return None;
    }
    is_postgres_pair_type(&value["source"]).then_some(IDENTITY_PATH)
}

pub(crate) fn needs_postgres_source_write_check(unit: &CodeUnit) -> bool {
    let source = unit.source.as_ref().and_then(|side| side.object_type);
    let target = unit.target.as_ref().and_then(|side| side.object_type);
    [source, target]
        .into_iter()
        .flatten()
        .any(|kind| PostgresSourceType::for_type(kind).is_some())
}

/// These cross-side and alternative identity shapes must also hold on writes.
/// Check the effective JSON, including fields kept by merge-on-write.
pub(crate) fn validate_postgres_source_write(value: &Value) -> crate::error::Result<()> {
    check_postgres_source_identity(value).map_err(Error::validation)
}

pub(super) fn check_postgres_source_identity(value: &Value) -> Result<(), String> {
    let source = &value["source"];
    let target = &value["target"];
    if PostgresSourceType::for_side(target).is_some() {
        return Err("PostgreSQL source-only types are not allowed on a target".into());
    }

    let Some(shape) = PostgresSourceType::for_side(source) else {
        return Ok(());
    };

    if value["kind"].as_str() != Some("databaseObject")
        || source["platform"].as_str() != Some("postgres")
    {
        return Err(
            "PostgreSQL source-only types require kind=databaseObject and source.platform=postgres"
                .into(),
        );
    }
    if source.get("package").is_some() {
        return Err("PostgreSQL source-only types cannot set source.package".into());
    }
    if source.get("database").is_some() && !nonblank(&source["database"]) {
        return Err(
            "source.database must be nonempty when set on a PostgreSQL source-only object".into(),
        );
    }
    if matches!(
        shape,
        PostgresSourceType::CatalogNamed | PostgresSourceType::Cast
    ) {
        if source.get("schema").is_some() {
            return Err("Database-scoped PostgreSQL types cannot set source.schema".into());
        }
    } else if !nonblank(&source["schema"]) {
        return Err("Schema-scoped PostgreSQL types require source.schema".into());
    }

    let name = source["name"]
        .as_str()
        .filter(|name| !name.trim().is_empty());
    match shape {
        PostgresSourceType::Cast if source.get("name").is_some() => {
            return Err("A PostgreSQL cast must not set source.name".into());
        }
        PostgresSourceType::RelationLocal if !name.is_some_and(relation_local_name) => {
            return Err(
                "A PostgreSQL rule needs a relation-local source.name (relation.rule)".into(),
            );
        }
        PostgresSourceType::Operator if !name.is_some_and(operator_symbol) => {
            return Err("A PostgreSQL operator needs a symbolic source.name".into());
        }
        PostgresSourceType::Cast => {}
        _ if name.is_none() => {
            return Err(
                "A named PostgreSQL source-only type requires a nonempty source.name".into(),
            );
        }
        _ => {}
    }

    check_type_pair(shape, source.get(IDENTITY_FIELD))?;
    for path in [
        "/target",
        "/parts",
        "/files/converted",
        "/extensions/snowconvert/publishedArtifact",
    ] {
        if value.pointer(path).is_some() {
            return Err(format!("PostgreSQL source-only types cannot set {path}"));
        }
    }
    if value
        .pointer("/codeStatus/conversion/status")
        .and_then(Value::as_str)
        == Some("completed")
    {
        return Err("A PostgreSQL source-only object cannot claim completed conversion".into());
    }
    if [
        "/signature/columns",
        "/signature/parameters/arguments",
        "/signature/parameters/returns",
    ]
    .iter()
    .filter_map(|path| value.pointer(path).and_then(Value::as_array))
    .flatten()
    .any(|entry| entry.get("targetName").is_some() || entry.get("targetType").is_some())
    {
        return Err("A PostgreSQL source-only object cannot carry target signature data".into());
    }
    Ok(())
}

fn nonblank(value: &Value) -> bool {
    value.as_str().is_some_and(|s| !s.trim().is_empty())
}

fn check_type_pair(
    shape: PostgresSourceType,
    identity: Option<&Value>,
) -> Result<Option<SourceIdentity>, String> {
    let (key, members): (&str, &[&str]) = match shape {
        PostgresSourceType::Operator => ("operatorOperands", &["right", "left"]),
        PostgresSourceType::Cast => ("castTypes", &["from", "to"]),
        _ if identity.is_none() => return Ok(None),
        _ => {
            return Err(
                "source.identity is only allowed for PostgreSQL operator and cast objects".into(),
            )
        }
    };
    let identity = identity
        .filter(|value| {
            value
                .as_object()
                .is_some_and(|obj| obj.len() == 1 && obj.contains_key(key))
        })
        .ok_or_else(|| format!("source.identity must set only {key}"))?;
    let decoded = SourceIdentity::deserialize(identity)
        .map_err(|err| format!("Invalid source.identity.{key}: {err}"))?;
    let types: [Option<&PostgresTypeRef>; 2] = match shape {
        PostgresSourceType::Operator => {
            let operands = decoded
                .operator_operands
                .as_ref()
                .ok_or_else(|| format!("source.identity.{key} must be an object"))?;
            [Some(&operands.right), operands.left.as_ref()]
        }
        _ => {
            let cast = decoded
                .cast_types
                .as_ref()
                .ok_or_else(|| format!("source.identity.{key} must be an object"))?;
            [Some(&cast.from), Some(&cast.to)]
        }
    };
    for (member, ty) in members.iter().zip(types) {
        if let Some(ty) = ty {
            if ty.schema.trim().is_empty() || ty.name.trim().is_empty() {
                return Err(format!(
                    "source.identity.{key}.{member} needs a resolved schema and name"
                ));
            }
        } else if identity[key].get(member).is_some() {
            return Err(format!(
                "source.identity.{key}.{member} must be omitted, not null"
            ));
        }
    }
    Ok(Some(decoded))
}

/// The producer resolves names. Check only that the stored rule name has
/// two identifier parts; dots and doubled quotes inside a quoted part are data.
fn relation_local_name(name: &str) -> bool {
    let Some(local) = after_identifier(name).and_then(|rest| rest.strip_prefix('.')) else {
        return false;
    };
    after_identifier(local) == Some("")
}

fn after_identifier(name: &str) -> Option<&str> {
    if let Some(quoted) = name.strip_prefix('"') {
        let mut rest = quoted;
        loop {
            let end = rest.find('"')?;
            let after = &rest[end + 1..];
            match after.strip_prefix('"') {
                Some(tail) => rest = tail,
                None => return (end > 0 || rest.len() < quoted.len()).then_some(after),
            }
        }
    }
    let mut chars = name.char_indices();
    let (_, first) = chars.next()?;
    let letter = |ch: char| ch.is_ascii_alphabetic() || !ch.is_ascii() || ch == '_';
    if !letter(first) {
        return None;
    }
    let end = chars.find(|&(_, ch)| !(letter(ch) || ch.is_ascii_digit() || ch == '$'));
    Some(end.map_or("", |(index, _)| &name[index..]))
}

fn operator_symbol(name: &str) -> bool {
    !name.contains("--")
        && !name.contains("/*")
        && name.bytes().all(|ch| b"+-*/<>=~!@#%^&|`?".contains(&ch))
}
