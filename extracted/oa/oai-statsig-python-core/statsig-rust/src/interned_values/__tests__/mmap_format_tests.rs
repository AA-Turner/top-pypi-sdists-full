use crate::interned_values::{INTERNED_MMAP_FORMAT_VERSION as CURRENT, mmap_data_v2::PREVIOUS};
use std::{collections::HashMap, process::Command};
use syn::{Data, DeriveInput, Fields, ImplItem, Item, Type, parse_quote, punctuated::Punctuated};

fn git(args: &[&str]) -> String {
    let output = Command::new("git")
        .current_dir(env!("CARGO_MANIFEST_DIR"))
        .args(args)
        .output()
        .unwrap();
    assert!(output.status.success(), "git {args:?} failed");
    String::from_utf8(output.stdout).unwrap()
}

fn declarations(base: Option<&str>) -> Vec<Item> {
    let mut items = Vec::new();
    for path in [
        "src/interned_values/mmap_data_v2.rs",
        "src/interned_values/mmap_data_v2/spec.rs",
        "src/interned_values/mmap_data_v2/evaluator_value.rs",
        "src/evaluation/rkyv_value.rs",
    ] {
        let source = match base {
            Some(rev) => git(&["show", &format!("{rev}:statsig-rust/{path}")]),
            None => std::fs::read_to_string(path).unwrap(),
        };
        items.extend(syn::parse_file(&source).unwrap().items);
    }
    items
}

fn current(items: &[Item]) -> u32 {
    let value = items.iter().find_map(|item| match item {
        Item::Const(c) if c.ident == "CURRENT" => Some(c.expr.as_ref()),
        _ => None,
    });
    match value {
        Some(syn::Expr::Lit(syn::ExprLit {
            lit: syn::Lit::Int(n),
            ..
        })) => n.base10_parse().unwrap(),
        _ => panic!("Expected a literal CURRENT mmap format"),
    }
}

fn derives_archive(attr: &syn::Attribute) -> bool {
    attr.path().is_ident("derive")
        && attr
            .parse_args_with(Punctuated::<syn::Path, syn::Token![,]>::parse_terminated)
            .unwrap()
            .iter()
            .any(|path| path.segments.last().unwrap().ident == "Archive")
}

fn versioned_fields(items: &[Item], version: u32) -> HashMap<Type, Type> {
    let expected: syn::ItemImpl =
        syn::parse_str(&format!("impl SpecLayout for Format<{version}> {{}}")).unwrap();
    let layout = items
        .iter()
        .find_map(|item| match item {
            Item::Impl(i) if i.self_ty == expected.self_ty && i.trait_ == expected.trait_ => {
                Some(i)
            }
            _ => None,
        })
        .unwrap_or_else(|| panic!("Missing SpecLayout for mmap v{version}"));
    let mut types = HashMap::new();
    for member in &layout.items {
        if let ImplItem::Type(ty) = member {
            let name = &ty.ident;
            types.insert(parse_quote!(V::#name), ty.ty.clone());
        }
    }
    types
}

fn archive_layout(items: &[Item], version: u32) -> HashMap<String, DeriveInput> {
    let types = versioned_fields(items, version);
    let mut archived = HashMap::new();
    for item in items {
        let mut decl: DeriveInput = match item {
            Item::Struct(s) => s.clone().into(),
            Item::Enum(e) => e.clone().into(),
            _ => continue,
        };
        if !decl.attrs.iter().any(derives_archive) {
            continue;
        }
        decl.attrs
            .retain(|attr| !attr.path().is_ident("derive") && !attr.path().is_ident("doc"));
        decl.vis = syn::Visibility::Inherited;
        match &mut decl.data {
            Data::Struct(syn::DataStruct {
                fields: Fields::Named(fields),
                ..
            }) => {
                // Resolve each version separately. A () placeholder adds no bytes.
                fields.named = std::mem::take(&mut fields.named)
                    .into_iter()
                    .filter_map(|mut field| {
                        field.vis = syn::Visibility::Inherited;
                        field.attrs.retain(|attr| !attr.path().is_ident("doc"));
                        if let Some(ty) = types.get(&field.ty) {
                            if *ty == parse_quote!(()) && field.attrs.is_empty() {
                                return None;
                            }
                            field.ty = ty.clone();
                        }
                        Some(field)
                    })
                    .collect();
            }
            Data::Enum(e) => {
                for variant in &mut e.variants {
                    variant.attrs.retain(|attr| !attr.path().is_ident("doc"));
                }
            }
            _ => {}
        }
        archived.insert(decl.ident.to_string(), decl);
    }
    archived
}

#[test]
#[ignore = "compares with a Git revision supplied by CI"]
fn lint_mmap_format() {
    let base = std::env::var("MMAP_FORMAT_BASE").expect("Set MMAP_FORMAT_BASE to the PR base");
    let before = declarations(Some(&base));
    let after = declarations(None);
    let old = current(&before);
    assert_eq!(current(&after), CURRENT);
    assert!(CURRENT >= old, "Cannot roll back the mmap writer version");
    if CURRENT > old {
        assert_eq!(PREVIOUS, Some(old), "A bump must keep the v{old} reader");
    }

    for version in std::iter::once(CURRENT).chain(PREVIOUS) {
        let fixture = format!("tests/data/interned_v{version}.mmap");
        // Lowercase a allows new fixtures but rejects edits and deletions.
        let changed = git(&[
            "diff",
            "--name-only",
            "--diff-filter=a",
            &base,
            "--",
            &fixture,
        ]);
        assert!(
            changed.is_empty(),
            "Keep the original {fixture} for the preload test"
        );
        let layout = archive_layout(&after, version);
        if version > old {
            continue;
        }
        for (name, original) in archive_layout(&before, version) {
            assert!(
                layout.get(&name) == Some(&original),
                "{name} changed for mmap v{version}. Bump CURRENT and preserve v{old} via SpecLayout."
            );
        }
    }
}
