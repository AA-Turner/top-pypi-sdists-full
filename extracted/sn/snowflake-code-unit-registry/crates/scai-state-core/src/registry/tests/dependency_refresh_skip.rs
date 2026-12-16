//! `DependencyRefreshHook` skips the refresh of a write that keeps every
//! dependency field. These tests check that no write leaves a stale derived
//! field: after each write, a full refresh of the stored registry changes no
//! unit ([`assert_current`]), and the stored units are the ones that a hook
//! that always refreshes writes ([`AlwaysRefresh`]).

use super::*;
use crate::migration::CURRENT_SCHEMA_VERSION;
use crate::registry::test_helpers::etl_unit_with_part_deps;
use serde_json::json;

/// The dependency hook with no skip: the reference of the differential test.
struct AlwaysRefresh;

impl RegistryHook for AlwaysRefresh {
    fn before_persist(
        &self,
        _kind: ChangeType,
        changes: Vec<CodeUnitChange>,
        registry: &CodeUnitRegistry,
        _options: &WriteOptions,
    ) -> Result<Vec<CodeUnitChange>> {
        DependencyRefreshHook::refresh(changes, registry)
    }
}

/// A registry with the built-in hooks, in their order, but [`AlwaysRefresh`]
/// in the place of `DependencyRefreshHook`.
fn init_always_refreshing(path: &std::path::Path) -> CodeUnitRegistry {
    let mut registry = CodeUnitRegistry::init(path).unwrap();
    registry.hooks = vec![
        Box::new(PathNormalizationHook),
        Box::new(ChecksumHook),
        Box::new(AlwaysRefresh),
        Box::new(CanonicalNameHook),
        Box::new(UpdatedAtHook),
    ];
    registry
}

/// The ids of [`seed`].
const SEEDED: [&str; 5] = ["a", "b", "c", "d", "e"];

/// The graph of the tests: `a` depends on `b` and on the missing `x`, `b` and
/// `d` depend on `c`, and a part of the ETL unit `e` depends on `d`.
fn seed(registry: &CodeUnitRegistry) {
    let units = [
        make_unit_with_deps("c", &[]),
        make_unit_with_deps("b", &["c"]),
        make_unit_with_deps("d", &["c"]),
        make_unit_with_deps("a", &["b", "x"]),
        etl_unit_with_part_deps("e", &[("p1", &[Some("d")])]),
    ];
    for mut unit in units {
        registry.create(&mut unit, None).unwrap();
    }
}

/// No stored unit is stale: a full refresh of the stored registry changes no
/// derived field.
fn assert_current(registry: &CodeUnitRegistry) {
    let mut in_memory = InMemoryRegistry::build(registry).unwrap();
    let dirty = in_memory.graph().refresh(false).unwrap();
    let mut stale: Vec<String> = dirty
        .iter()
        .filter_map(|&i| in_memory.unit(i).id.clone())
        .collect();
    stale.sort_unstable();
    assert!(stale.is_empty(), "stale units: {stale:?}");
}

fn rank(registry: &CodeUnitRegistry, id: &str) -> Option<i64> {
    topological_rank(&read_unit(registry, id))
}

fn required_by(registry: &CodeUnitRegistry, id: &str) -> Vec<String> {
    let mut ids: Vec<String> = dependency_view::required_by(&read_unit(registry, id))
        .map(str::to_string)
        .collect();
    ids.sort_unstable();
    ids
}

fn edges_missing(registry: &CodeUnitRegistry, id: &str) -> Vec<Option<bool>> {
    dependency_view::depends_on_with_origin(&read_unit(registry, id))
        .map(|(_, dep)| dep.is_missing)
        .collect()
}

fn transitive_missing(registry: &CodeUnitRegistry, id: &str) -> bool {
    read_unit(registry, id)
        .dependencies
        .is_some_and(|d| d.has_transitive_missing_dependencies)
}

/// The stored document of `id` with every `updatedAt` removed: the hooks stamp
/// the time of the write.
fn stored_without_times(registry: &CodeUnitRegistry, id: &str) -> Value {
    fn strip(value: &mut Value) {
        match value {
            Value::Object(map) => {
                map.remove("updatedAt");
                map.values_mut().for_each(strip);
            }
            Value::Array(items) => items.iter_mut().for_each(strip),
            _ => {}
        }
    }
    let mut value = read_raw_value(registry, id);
    strip(&mut value);
    value
}

#[test]
fn the_seeded_registry_is_current() {
    let dir = temp_dir();
    let registry = CodeUnitRegistry::init(dir.path()).unwrap();
    seed(&registry);
    assert_current(&registry);
    assert_eq!(
        SEEDED.map(|id| rank(&registry, id)),
        [Some(2), Some(1), Some(0), Some(1), Some(2)]
    );
    assert_eq!(required_by(&registry, "c"), ["b", "d"]);
    assert_eq!(edges_missing(&registry, "a"), [Some(false), Some(true)]);
    assert!(transitive_missing(&registry, "a") && !transitive_missing(&registry, "b"));
}

/// A write that keeps every dependency field reads only its own units: a unit
/// that does not parse does not fail it. A write that moves the graph loads
/// every unit, so the same unit fails it.
#[test]
fn a_write_that_keeps_every_dependency_field_loads_no_other_unit() {
    let dir = temp_dir();
    let registry = CodeUnitRegistry::init(dir.path()).unwrap();
    seed(&registry);
    write_raw(&registry, "z", "{ not json");

    registry
        .update("a", &[("planning.waveRank", json!(7))], None)
        .unwrap();
    let result = registry
        .update_batch(
            &[
                ("b", vec![("source.name", json!("b2"))]),
                ("e", vec![("planning.waveRank", json!(1))]),
            ],
            None,
        )
        .unwrap();
    assert!(result.failed.is_empty(), "{:?}", result.failed);
    assert!(result.side_effect_ids.is_empty());

    let moved = registry.update(
        "a",
        &[("dependencies.dependsOn", json!([{ "id": "b" }]))],
        None,
    );
    assert!(
        moved.is_err(),
        "a refresh loads the unit that does not parse"
    );
}

/// Writes that keep every dependency field, through each write path (a
/// change of `planning` beside the rank, a partial upsert, a batch), change
/// no derived field of any unit.
#[test]
fn a_write_that_keeps_every_dependency_field_leaves_every_unit_current() {
    let dir = temp_dir();
    let registry = CodeUnitRegistry::init(dir.path()).unwrap();
    seed(&registry);
    let before: Vec<CodeUnit> = SEEDED.iter().map(|id| read_unit(&registry, id)).collect();

    registry
        .update("a", &[("planning.waveRank", json!(7))], None)
        .unwrap();
    registry
        .update_batch(
            &[
                ("c", vec![("source.name", json!("c2"))]),
                ("e", vec![("planning.waveRank", json!(1))]),
            ],
            None,
        )
        .unwrap();
    let mut partial = CodeUnit {
        id: Some("b".to_string()),
        planning: Some(crate::generated::types::Planning {
            wave_rank: Some(3),
            ..Default::default()
        }),
        ..Default::default()
    };
    registry.upsert(&mut partial, None).unwrap();
    let mut whole = read_unit(&registry, "d");
    whole
        .planning
        .get_or_insert_with(Default::default)
        .wave_rank = Some(4);
    let result = registry.upsert_batch(&mut [whole], None).unwrap();
    assert!(result.failed.is_empty() && result.side_effect_ids.is_empty());
    let result = registry
        .update_where(
            "source.name = 'a'",
            &[("planning.waveRank", json!(8))],
            None,
        )
        .unwrap();
    assert_eq!(
        (result.succeeded.len(), result.side_effect_ids.len()),
        (1, 0)
    );

    assert_current(&registry);
    for (id, before) in SEEDED.iter().zip(&before) {
        assert!(
            graph_fields_equal(before, &read_unit(&registry, id)),
            "{id}"
        );
    }
    assert_eq!(
        read_unit(&registry, "b").planning.unwrap().wave_rank,
        Some(3)
    );
}

/// Each write that moves a field of the graph refreshes it: an edge that is
/// added, removed or moved (of the root or of a part), a part that is added, a
/// unit that goes missing, a created or deleted unit, and a write that sets a
/// derived field to a stale value. An edge or a part added or removed at the
/// end, with the others as stored, refreshes too. After each, no unit is
/// stale.
#[test]
fn each_write_that_moves_the_graph_refreshes_it() {
    type Write = fn(&CodeUnitRegistry);
    type Check = fn(&CodeUnitRegistry);
    let cases: [(&str, Write, Check); 16] = [
        (
            "an edge added after the others, which keep their fields",
            |r| {
                r.update(
                    "a",
                    &[(
                        "dependencies.dependsOn",
                        json!([
                            { "id": "b", "isMissing": false },
                            { "id": "x", "isMissing": true },
                            { "id": "d" }
                        ]),
                    )],
                    None,
                )
                .unwrap()
            },
            |r| assert_eq!(required_by(r, "d"), ["a", "e"]),
        ),
        (
            "a removed edge",
            |r| {
                r.update(
                    "a",
                    &[("dependencies.dependsOn", json!([{ "id": "x" }]))],
                    None,
                )
                .unwrap()
            },
            |r| {
                assert!(required_by(r, "b").is_empty());
                assert_eq!(rank(r, "a"), Some(0));
            },
        ),
        (
            "the last edge removed, the others keep their fields",
            |r| {
                r.update(
                    "a",
                    &[(
                        "dependencies.dependsOn",
                        json!([{ "id": "b", "isMissing": false }]),
                    )],
                    None,
                )
                .unwrap()
            },
            |r| {
                assert_eq!(edges_missing(r, "a"), [Some(false)]);
                assert!(!transitive_missing(r, "a"));
            },
        ),
        (
            "a part added after the others, which keep their fields",
            |r| {
                let mut e = read_unit(r, "e");
                let mut more = etl_unit_with_part_deps("more", &[("p2", &[Some("c")])]);
                e.parts
                    .as_mut()
                    .unwrap()
                    .append(more.parts.as_mut().unwrap());
                r.upsert(&mut e, None).unwrap();
            },
            |r| assert_eq!(required_by(r, "c"), ["b", "d", "e"]),
        ),
        (
            "a moved edge",
            |r| {
                r.update(
                    "b",
                    &[("dependencies.dependsOn", json!([{ "id": "d" }]))],
                    None,
                )
                .unwrap()
            },
            |r| {
                assert_eq!(required_by(r, "c"), ["d"]);
                assert_eq!((rank(r, "b"), rank(r, "a")), (Some(2), Some(3)));
            },
        ),
        (
            "a moved edge of a part",
            |r| {
                let mut e = read_unit(r, "e");
                e.parts.as_mut().unwrap()[0]
                    .dependencies
                    .as_mut()
                    .unwrap()
                    .depends_on[0]
                    .id = Some("c".to_string());
                r.upsert(&mut e, None).unwrap();
            },
            |r| {
                assert!(required_by(r, "d").is_empty());
                assert_eq!(required_by(r, "c"), ["b", "d", "e"]);
                assert_eq!(rank(r, "e"), Some(1));
            },
        ),
        (
            "a unit that goes missing",
            |r| r.update("c", &[("isMissing", json!(true))], None).unwrap(),
            |r| {
                assert_eq!(edges_missing(r, "b"), [Some(true)]);
                assert!(transitive_missing(r, "b") && transitive_missing(r, "e"));
            },
        ),
        (
            "a created unit that an edge named",
            |r| {
                r.create(&mut make_unit_with_deps("x", &[]), None)
                    .map(|_| ())
                    .unwrap()
            },
            |r| {
                assert_eq!(edges_missing(r, "a"), [Some(false), Some(false)]);
                assert!(!transitive_missing(r, "a"));
            },
        ),
        (
            "a deleted unit",
            |r| r.delete("c").unwrap(),
            |r| {
                assert_eq!(edges_missing(r, "b"), [Some(true)]);
                assert!(transitive_missing(r, "b") && transitive_missing(r, "e"));
            },
        ),
        (
            "an upsert of a new unit",
            |r| {
                r.upsert(&mut make_unit_with_deps("f", &["a"]), None)
                    .map(|_| ())
                    .unwrap()
            },
            |r| {
                assert_eq!(required_by(r, "a"), ["f"]);
                assert_eq!(rank(r, "f"), Some(3));
            },
        ),
        (
            "a block that moves from the root to a part",
            |r| {
                // `g` depends on `c` and on the missing `x` at its root
                let mut g = etl_unit_with_part_deps("g", &[("p1", &[])]);
                set_dependency_ids(&mut g, &["c", "x"]);
                r.create(&mut g, None).unwrap();
                let mut g = read_unit(r, "g");
                g.parts.as_mut().unwrap()[0].dependencies = g.dependencies.take();
                let parts = serde_json::to_value(&g.parts).unwrap();
                r.update(
                    "g",
                    &[("dependencies", Value::Null), ("parts", parts)],
                    None,
                )
                .unwrap();
            },
            |r| {
                assert_eq!(required_by(r, "c"), ["b", "d", "g"]);
                assert_eq!(
                    edges_missing(r, "g"),
                    [Some(false), Some(true)],
                    "no edge twice"
                );
                assert!(transitive_missing(r, "g"));
            },
        ),
        (
            "a stale requiredBy",
            |r| {
                r.update("c", &[("dependencies.requiredBy", json!([]))], None)
                    .unwrap()
            },
            |r| assert_eq!(required_by(r, "c"), ["b", "d"]),
        ),
        (
            "a stale rank",
            |r| {
                r.update("a", &[("planning.topologicalRank", json!(0))], None)
                    .unwrap()
            },
            |r| assert_eq!(rank(r, "a"), Some(2)),
        ),
        (
            "a stale isMissing of an edge",
            |r| {
                r.update(
                    "a",
                    &[(
                        "dependencies.dependsOn",
                        json!([{ "id": "b", "isMissing": true }, { "id": "x", "isMissing": false }]),
                    )],
                    None,
                )
                .unwrap()
            },
            |r| assert_eq!(edges_missing(r, "a"), [Some(false), Some(true)]),
        ),
        (
            "a stale hasTransitiveMissingDependencies",
            |r| {
                r.update(
                    "a",
                    &[(
                        "dependencies.hasTransitiveMissingDependencies",
                        json!(false),
                    )],
                    None,
                )
                .unwrap()
            },
            |r| assert!(transitive_missing(r, "a")),
        ),
        (
            "a batch of a change that keeps the graph and one that moves it",
            |r| {
                let result = r
                    .update_batch(
                        &[
                            ("d", vec![("planning.waveRank", json!(9))]),
                            (
                                "a",
                                vec![("dependencies.dependsOn", json!([{ "id": "d" }]))],
                            ),
                        ],
                        None,
                    )
                    .unwrap();
                assert!(result.failed.is_empty(), "{:?}", result.failed);
            },
            |r| {
                assert_eq!(required_by(r, "d"), ["a", "e"]);
                assert!(required_by(r, "b").is_empty());
                assert!(!transitive_missing(r, "a"));
            },
        ),
    ];
    for (name, write, check) in cases {
        let dir = temp_dir();
        let registry = CodeUnitRegistry::init(dir.path()).unwrap();
        seed(&registry);
        write(&registry);
        assert_current(&registry);
        check(&registry);
        println!("ok: {name}");
    }
}

/// A write that keeps the graph of a cycle (rank -1) and of a self-loop skips
/// the refresh and leaves both current.
#[test]
fn a_write_that_keeps_a_cycle_and_a_self_loop_leaves_them_current() {
    let dir = temp_dir();
    let registry = CodeUnitRegistry::init(dir.path()).unwrap();
    seed(&registry);
    for mut unit in [
        make_unit_with_deps("p", &["q"]),
        make_unit_with_deps("q", &["p"]),
        make_unit_with_deps("s", &["s", "c"]),
    ] {
        registry.create(&mut unit, None).unwrap();
    }
    assert_current(&registry);
    assert_eq!(
        (rank(&registry, "p"), rank(&registry, "s")),
        (Some(-1), Some(1))
    );

    let result = registry
        .update_batch(
            &[
                ("p", vec![("planning.waveRank", json!(1))]),
                ("s", vec![("source.name", json!("s2"))]),
            ],
            None,
        )
        .unwrap();
    assert!(result.failed.is_empty() && result.side_effect_ids.is_empty());
    assert_current(&registry);
    assert_eq!(
        (rank(&registry, "p"), rank(&registry, "s")),
        (Some(-1), Some(1))
    );
}

/// A unit with no topological rank (written before the hooks set one) forces
/// the full refresh, also on a write that keeps its dependency fields.
#[test]
fn a_write_of_a_unit_with_no_rank_refreshes_the_whole_graph() {
    let dir = temp_dir();
    let registry = CodeUnitRegistry::init(dir.path()).unwrap();
    seed(&registry);
    let mut legacy = serde_json::to_value(make_unit_with_deps("l", &["c"])).unwrap();
    legacy[SCHEMA_VERSION_FIELD] = json!(CURRENT_SCHEMA_VERSION);
    write_raw_value(&registry, "l", &legacy);
    assert_eq!(
        required_by(&registry, "c"),
        ["b", "d"],
        "the raw write is stale"
    );

    registry
        .update("l", &[("planning.waveRank", json!(1))], None)
        .unwrap();

    assert_current(&registry);
    assert_eq!(required_by(&registry, "c"), ["b", "d", "l"]);
    assert_eq!(rank(&registry, "l"), Some(1));
}

/// A unit made stale outside the hooks (a raw write) stays stale through a
/// write of another unit that keeps the graph: the skip repairs nothing that
/// it did not break. A write that moves the graph near it, or
/// `refresh_dependencies`, makes it current.
#[test]
fn a_unit_made_stale_outside_the_hooks_stays_stale_until_a_refresh() {
    let dir = temp_dir();
    let registry = CodeUnitRegistry::init(dir.path()).unwrap();
    seed(&registry);
    let mut c = read_raw_value(&registry, "c");
    c["dependencies"]["requiredBy"] = json!([]);
    write_raw_value(&registry, "c", &c);

    registry
        .update("a", &[("planning.waveRank", json!(7))], None)
        .unwrap();
    assert!(required_by(&registry, "c").is_empty());

    registry.refresh_dependencies().unwrap();
    assert_current(&registry);
    assert_eq!(required_by(&registry, "c"), ["b", "d"]);
}

/// The same writes, to a registry with the skip and to one with a hook that
/// always refreshes, store the same units after each write.
#[test]
fn the_skip_stores_what_a_refresh_of_every_write_stores() {
    type Write = fn(&CodeUnitRegistry);
    let writes: [Write; 14] = [
        |r| {
            r.update("a", &[("planning.waveRank", json!(7))], None)
                .unwrap()
        },
        |r| {
            r.update(
                "b",
                &[("dependencies.dependsOn", json!([{ "id": "d" }]))],
                None,
            )
            .unwrap()
        },
        |r| {
            r.update("b", &[("source.name", json!("b2"))], None)
                .unwrap()
        },
        |r| {
            r.create(&mut make_unit_with_deps("x", &["e"]), None)
                .map(|_| ())
                .unwrap()
        },
        |r| {
            r.update("c", &[("dependencies.requiredBy", json!(["a"]))], None)
                .unwrap()
        },
        |r| {
            r.update("x", &[("planning.waveRank", json!(2))], None)
                .unwrap()
        },
        |r| r.update("c", &[("isMissing", json!(true))], None).unwrap(),
        |r| r.delete("d").unwrap(),
        |r| {
            let mut e = read_unit(r, "e");
            e.planning.get_or_insert_with(Default::default).wave_rank = Some(5);
            r.upsert_batch(&mut [e], None).map(|_| ()).unwrap();
        },
        |r| {
            r.upsert(&mut make_unit_with_deps("d", &["c"]), None)
                .map(|_| ())
                .unwrap()
        },
        |r| {
            r.update("a", &[("planning.topologicalRank", json!(0))], None)
                .unwrap()
        },
        |r| {
            r.update("e", &[("planning.waveRank", json!(6))], None)
                .unwrap()
        },
        |r| {
            let mut e = read_unit(r, "e");
            let block = e.parts.as_mut().unwrap()[0].dependencies.take();
            let parts = serde_json::to_value(&e.parts).unwrap();
            let block = serde_json::to_value(block).unwrap();
            r.update("e", &[("dependencies", block), ("parts", parts)], None)
                .unwrap();
        },
        |r| {
            let mut e = read_unit(r, "e");
            e.parts.as_mut().unwrap()[0].dependencies = e.dependencies.take();
            let parts = serde_json::to_value(&e.parts).unwrap();
            r.update(
                "e",
                &[("dependencies", Value::Null), ("parts", parts)],
                None,
            )
            .unwrap();
        },
    ];
    let (skip_dir, always_dir) = (temp_dir(), temp_dir());
    let skip = CodeUnitRegistry::init(skip_dir.path()).unwrap();
    let always = init_always_refreshing(always_dir.path());
    seed(&skip);
    seed(&always);
    let ids = ["a", "b", "c", "d", "e", "x"];
    for (step, write) in writes.iter().enumerate() {
        write(&skip);
        write(&always);
        assert_current(&skip);
        for id in ids.iter().filter(|id| always.storage.exists(id).unwrap()) {
            assert_eq!(
                stored_without_times(&skip, id),
                stored_without_times(&always, id),
                "write {step}, unit {id}"
            );
        }
    }
}
