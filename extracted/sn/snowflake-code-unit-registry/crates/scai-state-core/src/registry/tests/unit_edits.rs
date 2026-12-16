use super::*;
use serde_json::json;

fn seed(registry: &CodeUnitRegistry, id: &str) {
    let mut unit = make_unit_with_deps(id, &[]);
    registry.create(&mut unit, None).unwrap();
    let mut raw = read_raw_value(registry, id);
    raw["target"] = json!({"name": "OLD", "objectType": "table"});
    raw["files"] = json!({
        "converted": {"path": "gone.sql", "checksum": "00000000000000000000000000000000"},
        "snapshot": {"path": "keep.sql"}, "futureFile": {"path": "other.sql"}
    });
    raw["extensions"] = json!({
        "triggerMetadata": {"pattern": "insteadOfInsert", "emulation": {"old": true}},
        "snowconvert": {"publishedArtifact": {"path": "gone.sql"}, "other": [1, 2]},
        "thirdParty": {"keep": true}
    });
    raw["codeStatus"] = json!({"userHistory": {"keep": true}, "reconcile": {"checks": ["old"]}});
    raw["signature"] = json!({"columns": [{"name": "old", "targetName": "OLD"}]});
    raw["parts"] = json!([{"name": "keep", "futurePart": [1, 2]}]);
    raw["future"] = json!({"keep": [1, 2]});
    write_raw_value(registry, id, &raw);
}

fn patch(value: Value) -> serde_json::Map<String, Value> {
    let Value::Object(patch) = value else {
        panic!("test patch must be an object");
    };
    patch
}

fn edit(id: &str) -> UnitEdit {
    UnitEdit {
        patch: patch(json!({"id": id})),
        checksum_mode: ChecksumMode::CONVERTED,
        target: TargetEdit::Clear,
        trigger_metadata: TriggerMetadataEdit::Replace(
            json!({"pattern": "afterUpdate"})
                .as_object()
                .unwrap()
                .clone(),
        ),
    }
}

#[test]
fn sparse_exact_edits_keep_omitted_flags_and_dependency_arrays() {
    let dir = temp_dir();
    let registry = CodeUnitRegistry::init(dir.path()).unwrap();
    registry
        .create(&mut make_unit_with_deps("predecessor", &[]), None)
        .unwrap();
    seed(&registry, "clear");
    let mut expected = read_raw_value(&registry, "clear");
    expected["inScope"] = json!(false);
    expected["isMissing"] = json!(true);
    expected["files"]["snapshot"]["path"] = json!("./keep.sql");
    expected["dependencies"]["dependsOn"] = json!([
        {"id": "predecessor", "relationTypes": ["SELECT"], "opaqueArray": [1, 2]}
    ]);
    write_raw_value(&registry, "clear", &expected);
    registry.refresh_dependencies().unwrap();
    // Seed opaque data after graph refresh, whose typed persistence is outside this test.
    expected = read_raw_value(&registry, "clear");
    expected["files"]["snapshot"]["path"] = json!("./keep.sql");
    expected["dependencies"]["dependsOn"][0]["opaqueArray"] = json!([1, 2]);
    expected["dependencies"]["futureArray"] = json!([3, 4]);
    write_raw_value(&registry, "clear", &expected);

    let mut clear = edit("clear");
    clear.trigger_metadata = TriggerMetadataEdit::Keep;
    let result = registry.upsert_batch_edits(&mut [clear]).unwrap();
    assert_eq!(result.succeeded, ["clear"]);
    assert!(result.failed.is_empty());
    let actual = read_raw_value(&registry, "clear");
    assert_eq!(actual["inScope"], json!(false));
    assert_eq!(actual["isMissing"], json!(true));
    expected.as_object_mut().unwrap().remove("target");
    expected["files"]
        .as_object_mut()
        .unwrap()
        .remove("converted");
    expected["extensions"]["snowconvert"]
        .as_object_mut()
        .unwrap()
        .remove("publishedArtifact");
    expected["updatedAt"] = actual["updatedAt"].clone();
    assert_eq!(actual, expected);

    let mut replace = edit("clear");
    replace.target = TargetEdit::Keep;
    replace.patch = patch(json!({
        "id": "clear",
        "dependencies": {"futureArray": [5]}
    }));
    let result = registry.upsert_batch_edits(&mut [replace]).unwrap();
    assert_eq!(result.succeeded, ["clear"]);
    assert!(result.failed.is_empty());
    let actual = read_raw_value(&registry, "clear");
    expected["dependencies"]["futureArray"] = json!([5]);
    expected["extensions"]["triggerMetadata"] = json!({"pattern": "afterUpdate"});
    expected["updatedAt"] = actual["updatedAt"].clone();
    assert_eq!(actual, expected);
}

#[test]
fn mixed_batch_clears_the_effective_row_and_keeps_the_failed_row() {
    let dir = temp_dir();
    let registry = CodeUnitRegistry::init(dir.path()).unwrap();
    seed(&registry, "clear");
    seed(&registry, "failed");
    seed(&registry, "merge");
    write_temp_source(dir.path(), "exists.sql", b"SELECT 1");
    let old = read_raw_value(&registry, "clear");
    let failed = read_raw_text(&registry, "failed");
    let _ = registry.find_all(FindOptions::default()).unwrap();
    let fields = ["id", "source.name", "target.name", "files.converted.path"];
    let stale = FindOptions {
        filter: Some("target.objectType = 'table'"),
        fields: Some(&fields),
        ..FindOptions::default()
    };
    assert_eq!(registry.find_all(stale).unwrap().len(), 3);

    let mut clear = edit("clear");
    clear.patch = patch(json!({
        "id": "clear",
        "signature": {"columns": [{"name": "fresh"}]},
        "codeStatus": {"reconcile": {"checks": ["fresh"]}}
    }));
    let result = registry
        .upsert_batch_edits(&mut [
            clear,
            UnitEdit {
                patch: patch(
                    json!({"id": "merge", "files": {"converted": {"path": "./exists.sql"}}}),
                ),
                checksum_mode: ChecksumMode::CONVERTED,
                ..UnitEdit::default()
            },
            UnitEdit {
                target: TargetEdit::Keep,
                ..edit("failed")
            },
        ])
        .unwrap();
    assert_eq!(result.succeeded, ["clear", "merge"]);
    assert_eq!(
        result
            .failed
            .iter()
            .map(|f| f.id.as_str())
            .collect::<Vec<_>>(),
        ["failed"]
    );
    assert_eq!(result.side_effect_ids, Vec::<String>::new());
    assert_eq!(read_raw_text(&registry, "failed"), failed);
    let merged = read_raw_value(&registry, "merge");
    assert_eq!(merged["target"]["name"], old["target"]["name"]);
    assert_eq!(merged["files"]["converted"]["path"], json!("exists.sql"));
    assert_eq!(
        converted_checksum(&registry, "merge"),
        Some(crate::compute_buffer_checksum(b"SELECT 1").to_string())
    );

    let mut expected = old;
    expected.as_object_mut().unwrap().remove("target");
    expected["files"]
        .as_object_mut()
        .unwrap()
        .remove("converted");
    expected["extensions"]["snowconvert"]
        .as_object_mut()
        .unwrap()
        .remove("publishedArtifact");
    expected["extensions"]["triggerMetadata"] = json!({"pattern": "afterUpdate"});
    expected["signature"] = json!({"columns": [{"name": "fresh"}]});
    expected["codeStatus"]["reconcile"]["checks"] = json!(["fresh"]);
    let actual = read_raw_value(&registry, "clear");
    expected["updatedAt"] = actual["updatedAt"].clone();
    assert_eq!(actual, expected);

    let reopened = CodeUnitRegistry::open(dir.path()).unwrap();
    let no_index = CodeUnitRegistry::with_storage(
        dir.path().to_path_buf(),
        Storage::open_without_index(&dir.path().join(REGISTRY_DIR)),
    );
    let indexed_reads = registry.index_reads_served();
    for reader in [&registry, &reopened, &no_index] {
        let rows = reader.find_all(stale).unwrap();
        let mut ids: Vec<_> = rows.iter().map(|row| row.id.as_deref().unwrap()).collect();
        ids.sort_unstable();
        assert_eq!(ids, ["failed", "merge"]);
        let full = reader.get_by_id("clear", None).unwrap();
        assert_eq!(
            serde_json::to_value(&full).unwrap(),
            serde_json::to_value(serde_json::from_value::<CodeUnit>(expected.clone()).unwrap())
                .unwrap()
        );
        let projected = reader.get_by_id("clear", Some(&fields)).unwrap();
        assert_eq!(projected.id.as_deref(), Some("clear"));
        assert!(projected.target.is_none());
        assert!(projected.files.and_then(|f| f.converted).is_none());
        assert_eq!(projected.source.unwrap().name, full.source.unwrap().name);
    }
    if index_enabled() {
        assert!(registry.index_reads_served() > indexed_reads);
    }

    let mut remove = edit("clear");
    remove.trigger_metadata = TriggerMetadataEdit::Remove;
    for _ in 0..2 {
        let result = registry.upsert_batch_edits(&mut [remove.clone()]).unwrap();
        assert_eq!(result.succeeded, ["clear"]);
        assert!(result.failed.is_empty());
        expected["extensions"]
            .as_object_mut()
            .unwrap()
            .remove("triggerMetadata");
        let actual = read_raw_value(&registry, "clear");
        expected["updatedAt"] = actual["updatedAt"].clone();
        assert_eq!(actual, expected);
    }
}

#[test]
fn a_conflicting_patch_and_a_restoring_hook_do_not_write_the_row() {
    struct Restore;
    impl RegistryHook for Restore {
        fn before_persist(
            &self,
            _: ChangeType,
            mut changes: Vec<CodeUnitChange>,
            _: &CodeUnitRegistry,
            _: &WriteOptions,
        ) -> Result<Vec<CodeUnitChange>> {
            assert_eq!(changes.len(), 1);
            let change = &mut changes[0];
            let before = change.before.as_ref().unwrap();
            assert_eq!(before.target.as_ref().unwrap().name.as_deref(), Some("OLD"));
            let after = change.after.as_mut().unwrap();
            assert!(after.target.is_none());
            assert!(after.files.as_ref().unwrap().converted.is_none());
            assert_eq!(
                after.extensions["triggerMetadata"],
                json!({"pattern": "afterUpdate"})
            );
            after.target = before.target.clone();
            Ok(changes)
        }
    }
    let dir = temp_dir();
    let mut registry = CodeUnitRegistry::init(dir.path()).unwrap();
    seed(&registry, "clear");
    let raw = read_raw_text(&registry, "clear");
    let mut conflict = edit("clear");
    conflict
        .patch
        .insert("extensions".into(), json!({"triggerMetadata": null}));
    conflict.checksum_mode = ChecksumMode::NONE;
    let failed = registry.upsert_batch_edits(&mut [conflict]).unwrap();
    assert!(failed.succeeded.is_empty());
    assert_eq!(failed.failed[0].error.code, 1007);
    assert_eq!(read_raw_text(&registry, "clear"), raw);

    registry.add_hook(Restore);
    let filter = FindOptions {
        filter: Some("target.objectType = 'table'"),
        ..FindOptions::default()
    };
    assert_eq!(registry.find_all(filter).unwrap().len(), 1);
    let failure = registry
        .upsert_batch_edits(&mut [edit("clear")])
        .unwrap_err();
    assert!(matches!(failure, Error::ValidationError { .. }));
    assert_eq!(read_raw_text(&registry, "clear"), raw);
    let rows = registry.find_all(filter).unwrap();
    assert_eq!(rows.len(), 1);
    assert_eq!(rows[0].id.as_deref(), Some("clear"));
}

#[test]
fn ordinary_batch_keeps_reporting_a_failed_input_as_a_successful_side_effect() {
    let dir = temp_dir();
    let registry = CodeUnitRegistry::init(dir.path()).unwrap();
    let mut provider = make_unit_with_deps("provider", &[]);
    registry.create(&mut provider, None).unwrap();
    let result = registry
        .create_batch(
            &mut [provider, make_unit_with_deps("dependent", &["provider"])],
            None,
        )
        .unwrap();
    assert_eq!(result.succeeded, ["dependent", "provider"]);
    assert_eq!(result.failed.len(), 1);
    assert_eq!(result.failed[0].id, "provider");
    assert_eq!(result.side_effect_ids, ["provider"]);
    assert_eq!(
        dependency_view::required_by(&read_unit(&registry, "provider")).collect::<Vec<_>>(),
        ["dependent"]
    );
}

#[test]
fn a_rejected_edit_can_still_receive_a_graph_only_side_effect() {
    let dir = temp_dir();
    let registry = CodeUnitRegistry::init(dir.path()).unwrap();
    let mut provider = make_unit_with_deps("provider", &[]);
    let mut dependent = make_unit_with_deps("dependent", &["provider"]);
    registry.create(&mut provider, None).unwrap();
    registry.create(&mut dependent, None).unwrap();
    let mut before = read_raw_value(&registry, "dependent");
    before["files"] = json!({"converted": {"path": "missing.sql"}});
    before["dependencies"]["dependsOn"][0]["futureEdge"] = json!({"keep": [1, 2]});
    before["extensions"] = json!({"triggerMetadata": {"keep": true}});
    write_raw_value(&registry, "dependent", &before);

    let result = registry
        .upsert_batch_edits(&mut [
            UnitEdit {
                target: TargetEdit::Keep,
                ..edit("dependent")
            },
            UnitEdit {
                patch: patch(json!({"id": "provider", "isMissing": true})),
                ..UnitEdit::default()
            },
        ])
        .unwrap();
    assert_eq!(result.succeeded, ["provider"]);
    assert_eq!(result.failed.len(), 1);
    assert_eq!(result.failed[0].id, "dependent");
    assert_eq!(result.side_effect_ids, ["dependent"]);
    let after = read_raw_value(&registry, "dependent");
    before["dependencies"]["dependsOn"][0]["isMissing"] = json!(true);
    before["dependencies"]["hasTransitiveMissingDependencies"] = json!(true);
    before["updatedAt"] = after["updatedAt"].clone();
    assert_eq!(after, before);
}

#[test]
fn postgres_operator_identity_replaces_the_whole_pair() {
    for method in ["upsert", "update", "edit"] {
        let dir = temp_dir();
        let registry = CodeUnitRegistry::init(dir.path()).unwrap();
        let scalar = json!({"schema": "pg_catalog", "name": "int4", "form": "scalar"});
        let source = json!({
            "objectType": "operator", "schema": "s", "name": "!",
            "identity": {"operatorOperands": {"left": scalar, "right": scalar}}
        });
        let mut binary: CodeUnit =
            serde_json::from_value(postgres_source_row("op", source)).unwrap();
        registry.create(&mut binary, None).unwrap();
        let prefix = json!({"operatorOperands": {"right": scalar}});
        match method {
            "upsert" => {
                let mut prefix_patch = serde_json::from_value(json!({
                    "id": "op", "source": {"identity": prefix}
                }))
                .unwrap();
                registry.upsert(&mut prefix_patch, None).unwrap();
            }
            "update" => registry
                .update("op", &[("source.identity", prefix.clone())], None)
                .unwrap(),
            "edit" => {
                let result = registry
                    .upsert_batch_edits(&mut [UnitEdit {
                        patch: patch(json!({"id": "op", "source": {"identity": prefix}})),
                        ..UnitEdit::default()
                    }])
                    .unwrap();
                assert_eq!(result.succeeded, ["op"]);
            }
            _ => unreachable!(),
        }
        let raw = read_raw_value(&registry, "op");
        assert_eq!(raw["source"]["identity"], prefix, "{method}");
        assert_eq!(
            raw["source"]["canonicalName"],
            json!("db.s.!(pg_catalog.int4)"),
            "{method}"
        );
    }
}

#[test]
fn postgres_batch_rejections_do_not_participate_in_the_dependency_graph() {
    for exact in [false, true] {
        let dir = temp_dir();
        let registry = CodeUnitRegistry::init(dir.path()).unwrap();
        registry
            .create(&mut make_unit_with_deps("provider", &[]), None)
            .unwrap();
        let mut invalid: CodeUnit = serde_json::from_value(postgres_source_row(
            "invalid",
            json!({"objectType": "cast"}),
        ))
        .unwrap();
        set_dependency_ids(&mut invalid, &["provider"]);
        let dependent = make_unit_with_deps("dependent", &["invalid"]);
        let result = if exact {
            let mut invalid_edit = edit("invalid");
            invalid_edit.patch = patch(serde_json::to_value(invalid).unwrap());
            let dependent = UnitEdit::try_from(UnitWrite {
                code_unit: dependent,
                checksum_mode: ChecksumMode::NONE,
            })
            .unwrap();
            registry.upsert_batch_edits(&mut [invalid_edit, dependent])
        } else {
            registry.create_batch(&mut [invalid, dependent], None)
        }
        .unwrap();
        assert_eq!(result.succeeded, ["dependent"]);
        assert_eq!(result.failed.len(), 1);
        assert_eq!(result.failed[0].id, "invalid");
        assert_eq!(result.failed[0].error.code, 1007);
        assert!(result.side_effect_ids.is_empty());
        assert!(!registry.storage.exists("invalid").unwrap());
        assert_eq!(
            dependency_view::required_by(&read_unit(&registry, "provider")).count(),
            0
        );
        let dependent = read_unit(&registry, "dependent");
        assert_eq!(
            dependent.dependencies.unwrap().depends_on[0].is_missing,
            Some(true)
        );
    }
}

#[test]
fn an_external_change_rejects_only_its_edit_and_discards_the_old_graph_result() {
    struct ExternalChange;
    impl RegistryHook for ExternalChange {
        fn before_persist(
            &self,
            _: ChangeType,
            changes: Vec<CodeUnitChange>,
            registry: &CodeUnitRegistry,
            _: &WriteOptions,
        ) -> Result<Vec<CodeUnitChange>> {
            if changes.iter().any(|row| row.id == "provider") {
                let mut raw = read_raw_value(registry, "provider");
                raw["externalEdit"] = json!("keep");
                raw["isMissing"] = json!(true);
                fs::write(
                    registry.storage.files().path_for("provider"),
                    serde_json::to_vec(&raw).unwrap(),
                )
                .unwrap();
            }
            Ok(changes)
        }
    }
    let dir = temp_dir();
    let mut registry = CodeUnitRegistry::init(dir.path()).unwrap();
    registry
        .create(&mut make_unit_with_deps("provider", &[]), None)
        .unwrap();
    index_served(&registry, "before the external edit", || {
        registry.find_all(FindOptions::default()).unwrap()
    });
    let mut expected_provider = read_raw_value(&registry, "provider");
    expected_provider["externalEdit"] = json!("keep");
    expected_provider["isMissing"] = json!(true);
    registry.add_hook(ExternalChange);
    let mut provider = edit("provider");
    provider.patch.insert("inScope".into(), json!(false));
    let dependent = UnitEdit::try_from(UnitWrite {
        code_unit: make_unit_with_deps("dependent", &["provider"]),
        checksum_mode: ChecksumMode::NONE,
    })
    .unwrap();

    let result = registry
        .upsert_batch_edits(&mut [provider, dependent])
        .unwrap();
    assert_eq!(result.succeeded, ["dependent"]);
    assert_eq!(result.failed.len(), 1);
    assert_eq!(result.failed[0].id, "provider");
    assert_eq!(result.failed[0].error.code, 1007);
    assert_eq!(result.side_effect_ids, ["provider"]);
    let actual_provider = read_raw_value(&registry, "provider");
    expected_provider["dependencies"] = actual_provider["dependencies"].clone();
    expected_provider["updatedAt"] = actual_provider["updatedAt"].clone();
    assert_eq!(actual_provider, expected_provider);
    let dependent = read_unit(&registry, "dependent");
    assert_eq!(
        dependent.dependencies.unwrap().depends_on[0].is_missing,
        Some(true)
    );
}

#[test]
fn an_invalid_postgres_hook_result_does_not_write_any_rows() {
    struct CompleteConversion;
    impl RegistryHook for CompleteConversion {
        fn before_persist(
            &self,
            _: ChangeType,
            mut changes: Vec<CodeUnitChange>,
            _: &CodeUnitRegistry,
            _: &WriteOptions,
        ) -> Result<Vec<CodeUnitChange>> {
            let change = changes
                .iter_mut()
                .find(|change| change.id == "postgres")
                .unwrap();
            let unit = change.after.as_mut().unwrap();
            let mut raw = serde_json::to_value(&unit)?;
            raw["codeStatus"]["conversion"]["status"] = json!("completed");
            *unit = serde_json::from_value(raw)?;
            Ok(changes)
        }
    }
    let dir = temp_dir();
    let mut registry = CodeUnitRegistry::init(dir.path()).unwrap();
    registry.add_hook(CompleteConversion);
    let mut exact = edit("postgres");
    exact.patch = patch(postgres_source_row(
        "postgres",
        json!({"objectType": "extension", "name": "ext"}),
    ));
    let other = UnitEdit::try_from(UnitWrite {
        code_unit: make_unit_with_deps("other", &["postgres"]),
        checksum_mode: ChecksumMode::NONE,
    })
    .unwrap();
    let error = registry
        .upsert_batch_edits(&mut [exact, other])
        .unwrap_err();
    assert!(matches!(error, Error::ValidationError { .. }));
    assert_eq!(registry.storage.file_ids().unwrap(), Vec::<String>::new());
}

#[test]
fn an_exact_edit_can_make_an_effective_postgres_row_source_only() {
    let dir = temp_dir();
    let registry = CodeUnitRegistry::init(dir.path()).unwrap();
    let mut row: CodeUnit = serde_json::from_value(postgres_source_row(
        "clear",
        json!({"objectType": "extension", "name": "ext"}),
    ))
    .unwrap();
    registry.create(&mut row, None).unwrap();
    let mut raw = read_raw_value(&registry, "clear");
    raw["target"] = json!({"platform": "snowflake", "name": "OLD"});
    raw["files"] = json!({"converted": {"path": "gone.sql"}, "snapshot": {"path": "keep.sql"}});
    raw["extensions"] = json!({
        "triggerMetadata": {"old": true},
        "snowconvert": {"publishedArtifact": {"path": "gone.sql"}, "other": "keep"},
    });
    raw["codeStatus"]["conversion"]["status"] = json!("completed");
    raw["signature"] = json!({"columns": [{"name": "old", "targetName": "OLD"}]});
    raw["future"] = json!({"extra": [1, 2]});
    write_raw_value(&registry, "clear", &raw);
    write_raw(&registry, "unrelated", "{ not json");

    let mut edit = edit("clear");
    let failed = registry.upsert_batch_edits(&mut [edit.clone()]).unwrap();
    assert!(failed.succeeded.is_empty());
    assert_eq!(failed.failed[0].error.code, 1007);
    assert_eq!(read_raw_value(&registry, "clear"), raw);

    edit.patch = patch(json!({
        "id": "clear",
        "codeStatus": {"conversion": {"status": "excluded"}},
        "signature": {"columns": []}
    }));
    let result = registry.upsert_batch_edits(&mut [edit.clone()]).unwrap();
    assert_eq!(result.succeeded, ["clear"]);
    assert!(result.failed.is_empty() && result.side_effect_ids.is_empty());
    let saved = read_raw_value(&registry, "clear");
    raw.as_object_mut().unwrap().remove("target");
    raw["files"].as_object_mut().unwrap().remove("converted");
    raw["extensions"]["snowconvert"]
        .as_object_mut()
        .unwrap()
        .remove("publishedArtifact");
    raw["extensions"]["triggerMetadata"] = json!({"pattern": "afterUpdate"});
    raw["codeStatus"]["conversion"] = json!({
        "status": "excluded", "updatedAt": saved["updatedAt"]
    });
    raw["signature"]["columns"] = json!([]);
    raw["updatedAt"] = saved["updatedAt"].clone();
    assert_eq!(saved, raw);

    edit.patch.insert(
        "dependencies".into(),
        json!({"dependsOn": [{"id": "other"}]}),
    );
    assert!(registry.upsert_batch_edits(&mut [edit]).is_err());
    assert_eq!(read_raw_value(&registry, "clear"), saved);
}

#[test]
fn sparse_edits_validate_the_effective_row_and_assign_ids() {
    let dir = temp_dir();
    let registry = CodeUnitRegistry::init(dir.path()).unwrap();
    seed(&registry, "invalid");
    let before = read_raw_text(&registry, "invalid");
    let mut batch = [
        UnitEdit {
            patch: patch(json!({"files": {"snapshot": {"path": "./new.sql"}}})),
            trigger_metadata: TriggerMetadataEdit::Replace(patch(json!({"fresh": true}))),
            ..UnitEdit::default()
        },
        UnitEdit {
            patch: patch(json!({"id": "invalid", "inScope": "not a boolean"})),
            ..UnitEdit::default()
        },
        UnitEdit {
            patch: patch(json!({"id": "bad-owner", "extensions": []})),
            trigger_metadata: TriggerMetadataEdit::Replace(patch(json!({}))),
            ..UnitEdit::default()
        },
        UnitEdit {
            patch: patch(json!({"id": 7})),
            ..UnitEdit::default()
        },
        UnitEdit {
            patch: patch(json!({"id": UNKNOWN_ID})),
            ..UnitEdit::default()
        },
    ];
    let result = registry.upsert_batch_edits(&mut batch).unwrap();
    let id = batch[0].id().unwrap();
    assert_eq!(result.succeeded, [id, UNKNOWN_ID]);
    assert_eq!(result.failed.len(), 3);
    assert_eq!(result.failed[2].id, UNKNOWN_ID);
    assert_eq!(result.failed[2].error.code, 1007);
    assert_eq!(result.failed[0].id, "invalid");
    assert_eq!(result.failed[0].error.code, 1009);
    assert_eq!(result.failed[1].id, "bad-owner");
    assert_eq!(result.failed[1].error.code, 1007);
    assert_eq!(read_raw_text(&registry, "invalid"), before);
    assert_eq!(registry.storage.read_raw("bad-owner").unwrap(), None);
    let raw = read_raw_value(&registry, id);
    assert_eq!(
        raw[SCHEMA_VERSION_FIELD],
        json!(crate::CURRENT_SCHEMA_VERSION)
    );
    assert_eq!(raw["files"]["snapshot"]["path"], json!("new.sql"));
    assert_eq!(raw["extensions"]["triggerMetadata"], json!({"fresh": true}));
}

#[test]
fn an_exact_edit_never_rewrites_a_bad_raw_input_or_its_version() {
    let dir = temp_dir();
    let registry = CodeUnitRegistry::init(dir.path()).unwrap();
    seed(&registry, "clear");
    let mut unstamped = read_raw_value(&registry, "clear");
    unstamped
        .as_object_mut()
        .unwrap()
        .remove(SCHEMA_VERSION_FIELD);
    write_raw_value(&registry, "clear", &unstamped);
    write_raw(&registry, "broken", "{ not json");
    let result = registry
        .upsert_batch_edits(&mut [edit("clear"), edit("broken")])
        .unwrap();
    assert_eq!(result.succeeded, ["clear"]);
    assert_eq!(result.failed[0].id, "broken");
    assert_eq!(result.failed[0].error.code, 1009);
    assert_eq!(read_raw_text(&registry, "broken"), "{ not json");
    let saved = read_raw_value(&registry, "clear");
    assert!(saved.get(SCHEMA_VERSION_FIELD).is_none());
    assert_eq!(saved["signature"], unstamped["signature"]);
    assert_eq!(saved["codeStatus"], unstamped["codeStatus"]);

    let mut wrong_version = edit("clear");
    wrong_version.patch.insert(
        SCHEMA_VERSION_FIELD.into(),
        json!(crate::CURRENT_SCHEMA_VERSION + 1),
    );
    let result = registry.upsert_batch_edits(&mut [wrong_version]).unwrap();
    assert!(result.succeeded.is_empty());
    assert_eq!(result.failed[0].error.code, 1007);
    assert_eq!(read_raw_value(&registry, "clear"), saved);

    let mut conflict = edit("clear");
    conflict.patch.insert("target".into(), Value::Null);
    let error = registry
        .upsert_batch_edits(&mut [conflict, edit("clear")])
        .unwrap_err();
    assert!(matches!(error, Error::DuplicateBatchId { .. }));
    assert_eq!(read_raw_value(&registry, "clear"), saved);
}
