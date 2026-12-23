use super::*;
use crate::specs_response::param_store_types::ParameterStore;

#[test]
fn only_the_exact_successor_can_claim_the_retired_maps() {
    let reuse = ProtobufMapReuse::default();
    let previous = Arc::default();
    let current = Arc::default();
    let unrelated = Arc::default();
    reuse.publish(&previous, &current, ProtobufMapChanges::default());
    let link = Arc::downgrade(&previous);
    drop(previous);

    assert!(reuse.take_for(&unrelated).is_none());
    reuse.discard_stale(&current);
    assert!(link.upgrade().is_some());
    reuse.discard_stale(&unrelated);
    assert!(link.upgrade().is_none());
}

#[test]
fn protobuf_map_reuse_reconciles_alternating_gate_layer_and_condition_edits() {
    use super::super::{SpecsFieldChecksums, condition_from_pb, spec_from_pb};
    use crate::specs_response::specs_hash_map::SpecPointer;
    use pb::SpecsEnvelopeKind as Kind;

    let reuse = ProtobufMapReuse::default();
    let mut current = Arc::new(SpecsResponseFull::default());
    let mut candidate = SpecsResponseFull::default();
    for (version, old, new) in [(1, "b", "a"), (2, "a", "b"), (3, "b", "a")] {
        let mut changes = ProtobufMapChanges::default();
        let removed = pb::RulesetsResponseDeletions {
            condition_map: vec![old.into()],
            layer_configs: vec![format!("layer-{old}")],
            ..Default::default()
        };
        changes.record_deletions(&removed);
        candidate.apply_deletions(removed, &mut SpecsFieldChecksums::from_specs(&current));

        let condition = condition_from_pb(pb::Condition {
            condition_type: pb::ConditionType::Public as i32,
            ..Default::default()
        })
        .unwrap();
        candidate
            .condition_map
            .insert(InternedString::from_str_ref(new), condition);
        changes.record_entity(Kind::Condition, new);

        let spec = |entity: pb::EntityType| {
            let wire = pb::Spec {
                entity: entity as i32,
                version,
                ..Default::default()
            };
            SpecPointer::from_spec(spec_from_pb(version.to_string(), wire).unwrap())
        };
        candidate.feature_gates.insert(
            InternedString::from_str_ref("gate"),
            spec(pb::EntityType::EntityFeatureGate),
        );
        changes.record_entity(Kind::FeatureGate, "gate");
        let layer = format!("layer-{new}");
        candidate.layer_configs.insert(
            InternedString::from_str_ref(&layer),
            spec(pb::EntityType::EntityLayer),
        );
        changes.record_entity(Kind::LayerConfig, &layer);

        let next = Arc::new(candidate);
        reuse.publish(&current, &next, changes);
        drop(current);
        candidate = reuse.take_for(&next).unwrap();
        assert_eq!(candidate, *next);
        current = next;
    }

    let removed = pb::RulesetsResponseDeletions {
        condition_map: vec!["a".into()],
        feature_gates: vec!["gate".into()],
        layer_configs: vec!["layer-a".into()],
        ..Default::default()
    };
    let mut changes = ProtobufMapChanges::default();
    changes.record_deletions(&removed);
    let empty = Arc::new(SpecsResponseFull::default());
    reuse.publish(&current, &empty, changes);
    drop(current);
    assert_eq!(reuse.take_for(&empty).unwrap(), *empty);
}

#[cfg(feature = "experimental_compact_conditions")]
#[test]
fn reused_map_tracks_changed_bucket_salts_without_mutating_the_serving_snapshot() {
    use super::super::condition_from_pb;

    let reuse = ProtobufMapReuse::default();
    let key = InternedString::from_str_ref("bucket");
    let salt = InternedString::from_str_ref("salt");
    let mut current = Arc::new(SpecsResponseFull::default());
    let mut next = SpecsResponseFull::default();
    for value in ["a", "b", "c"] {
        let condition = condition_from_pb(pb::Condition {
            condition_type: pb::ConditionType::UserBucket as i32,
            operator: Some(pb::Operator::Lt as i32),
            additional_values: Some(format!(r#"{{"salt":"{value}"}}"#).into_bytes()),
            ..Default::default()
        })
        .unwrap();
        next.condition_map.insert(key.clone(), condition);
        let mut changes = ProtobufMapChanges::default();
        changes.record_entity(pb::SpecsEnvelopeKind::Condition, key.as_str());
        let published = Arc::new(next);
        reuse.publish(&current, &published, changes);
        drop(current);
        current = published;
        next = reuse.take_for(&current).unwrap();
        let serving = &current.condition_map[&key];
        let copy = next.condition_map.get_mut(&key).unwrap();
        assert!(Arc::ptr_eq(&serving.metadata, &copy.metadata));
        assert_eq!(
            copy.additional_values.as_ref().unwrap()[&salt].as_str(),
            value
        );
        copy.additional_values = None;
        assert_eq!(
            serving.additional_values.as_ref().unwrap()[&salt].as_str(),
            value
        );
    }
}

#[test]
fn persistent_readers_release_retired_maps_and_do_not_disable_later_reuse() {
    let reuse = ProtobufMapReuse::default();
    let publish = |previous: &Arc<SpecsResponseFull>| {
        let next = Arc::default();
        reuse.publish(previous, &next, ProtobufMapChanges::default());
        next
    };

    // A pinned bootstrap and one brief reader still allow reuse.
    let bootstrap = Arc::default();
    let second = publish(&bootstrap);
    assert!(reuse.take_for(&second).is_none());
    let brief = Arc::clone(&second);
    let third = publish(&second);
    drop((second, brief));
    assert!(reuse.take_for(&third).is_some());

    // Readers hold two successive snapshots across updates.
    let fourth = publish(&third);
    assert!(reuse.take_for(&fourth).is_none());
    let reader = Arc::clone(&fourth);
    let fifth = publish(&fourth);
    drop(fourth);
    assert!(reuse.take_for(&fifth).is_none());
    let old = Arc::downgrade(&fifth);
    let other_reader = Arc::clone(&fifth);
    let next = publish(&fifth);
    drop((fifth, other_reader));
    assert!(old.upgrade().is_none());
    assert!(reuse.take_for(&next).is_none());

    let brief = Arc::clone(&next);
    let last = publish(&next);
    drop((next, brief));
    assert!(reuse.take_for(&last).is_some());
    drop((bootstrap, third, reader));
}

#[test]
fn absent_and_empty_parameter_store_maps_stay_distinct() {
    let name = InternedString::from_str_ref("changed_store");
    let mut old = SpecsResponseFull::default();
    let mut new = SpecsResponseFull {
        param_stores: Some(HashMap::from([(
            name.clone(),
            ParameterStore {
                parameters: HashMap::new(),
                target_app_ids: None,
                version: Some(7),
                checksum: None,
            },
        )])),
        ..SpecsResponseFull::default()
    };
    let changes = || ProtobufMapChanges {
        param_stores: vec![name.clone()],
        ..ProtobufMapChanges::default()
    };
    changes().reconcile(&mut old, &new);
    assert_eq!(old.param_stores, new.param_stores);

    new.param_stores.as_mut().unwrap().remove(&name);
    changes().reconcile(&mut old, &new);
    assert_eq!(old.param_stores, Some(HashMap::new()));

    new.param_stores = None;
    changes().reconcile(&mut old, &new);
    assert!(old.param_stores.is_none());
}
