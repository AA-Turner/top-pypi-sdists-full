//! The unit tests of [`super`]: each Nordic rule of #7257 (#7483) and every
//! function of the module, plus one sentence per rule family through
//! [`convert_sentence`](super::super::convert_sentence).

use super::*;

fn da() -> Converter {
    super::super::converter_for(LANG_DA)
}

fn rest(t: &[&str]) -> Vec<String> {
    t.iter().map(|s| s.to_string()).collect()
}

#[test]
fn place_is_the_lowest_digit() {
    assert_eq!(place(&BigInt::from(1905)), BigInt::from(1));
    assert_eq!(place(&BigInt::from(1900)), BigInt::from(100));
    assert_eq!(place(&BigInt::from(5000)), BigInt::from(1000));
}

#[test]
fn and_groups_join_below_the_lowest_digit() {
    let c = da();
    let read = |t: &str| match read_and_groups(&c, LANG_DA, TO_CARDINAL, t) {
        Some(W2nValue::Int(v)) => Some(v),
        _ => None,
    };
    assert_eq!(
        read("nitten hundrede fem og firs"),
        Some(BigInt::from(1985))
    );
    assert_eq!(read("to tusind og tre hundrede"), Some(BigInt::from(2300)));
    assert_eq!(read("en og tyve"), Some(BigInt::from(21)));
    assert_eq!(read("fem og seks"), None);
    assert_eq!(read("fem tusind og seks tusind"), None);
    assert_eq!(read("fem tusind"), None);
    assert_eq!(
        read("tre hundrede og halvtreds tusind"),
        Some(BigInt::from(350_000))
    );
    assert_eq!(
        read("en million og tre hundrede tusind"),
        Some(BigInt::from(1_300_000))
    );
    assert_eq!(read("ti tusind og fem tusind"), None);
    assert_eq!(
        read("en million og to hundrede og halvtreds tusind"),
        Some(BigInt::from(1_250_000))
    );
    assert_eq!(read("fem tusind og to millioner"), None);
    assert_eq!(read("ti og fem"), None);
}

#[test]
fn and_splits_two_scaled_groups_and_the_article() {
    let c = da();
    assert!(and_splits(
        &c,
        LANG_DA,
        "fem tusind og seks",
        &rest(&[" ", "tusind"])
    ));
    assert!(!and_splits(
        &c,
        LANG_DA,
        "to tusind og tre",
        &rest(&[" ", "hundrede"])
    ));
    assert!(and_splits(
        &c,
        LANG_DA,
        "tusind og et",
        &rest(&[" ", "par"])
    ));
    assert!(!and_splits(
        &c,
        LANG_DA,
        "hundrede og en",
        &rest(&[" ", "kroner"])
    ));
    assert!(!and_splits(
        &c,
        LANG_DA,
        "tusind og én",
        &rest(&[" ", "nat"])
    ));
    assert!(!and_splits(
        &c,
        LANG_DA,
        "en og tyve",
        &rest(&[" ", "kroner"])
    ));
    assert!(!and_splits(&c, LANG_DA, "fem og tyve tusind", &rest(&[])));
    // A larger scale after the group keeps it in the number.
    assert!(!and_splits(
        &c,
        LANG_DA,
        "tre hundrede og halvtreds",
        &rest(&[" ", "tusind"])
    ));
    assert!(!and_splits(
        &c,
        LANG_DA,
        "tre hundrede og halvtreds tusind",
        &rest(&[])
    ));
    assert!(and_splits(
        &c,
        LANG_DA,
        "ti tusind og fem tusind",
        &rest(&[])
    ));
    assert!(and_splits(&c, LANG_DA, "fem og seks", &rest(&[])));
    // At the end of the sentence the one is the unit: the year 2001.
    assert!(!and_splits(&c, LANG_DA, "to tusind og en.", &rest(&[])));
    assert!(!and_splits(&c, LANG_DA, "to tusind og en", &rest(&[])));
    assert!(and_splits(
        &c,
        LANG_DA,
        "fem tusind og to",
        &rest(&[" ", "millioner"])
    ));
    assert!(!and_splits(
        &c,
        LANG_DA,
        "fem tusind og seks,",
        &rest(&[" ", "tusind"])
    ));
}

#[test]
fn scale_groups() {
    assert_eq!(scale_group(&BigInt::from(1900)), BigInt::from(100));
    assert_eq!(scale_group(&BigInt::from(20_000)), BigInt::from(1000));
    assert_eq!(
        scale_group(&BigInt::from(3_000_000)),
        BigInt::from(1_000_000)
    );
    assert_eq!(scale_group(&BigInt::from(20)), BigInt::from(10));
}

#[test]
fn no_unit_and_tens_stay_two_numbers() {
    let c = super::super::converter_for(LANG_NO);
    assert!(read_and_groups(&c, LANG_NO, TO_CARDINAL, "fem og tjue").is_none());
    assert!(and_splits(&c, LANG_NO, "fem og tjue", &rest(&[])));
}

#[test]
fn nordic_months_are_for_the_ranks_only() {
    assert!(is_month(LANG_DA, Some("maj")));
    assert!(is_month(LANG_SV, Some("augusti")));
    assert!(!is_month("de", Some("mai")));
    assert!(super::super::months(LANG_DA).is_empty());
}

#[test]
fn sv_och_joins_and_splits() {
    let c = super::super::converter_for(LANG_SV);
    assert!(
        matches!(read_and_groups(&c, LANG_SV, TO_CARDINAL, "hundra och fem"), Some(W2nValue::Int(v)) if v == BigInt::from(105))
    );
    assert!(and_splits(
        &c,
        LANG_SV,
        "två hundra och tre",
        &rest(&[" ", "hundra"])
    ));
    assert!(and_splits(&c, LANG_SV, "fem och sex", &rest(&[])));
    assert!(read_and_groups(&c, LANG_SV, TO_CARDINAL, "tio och fem").is_none());
}

fn sentence(text: &str, lang: &str) -> String {
    super::super::convert_sentence(text, lang, TO_CARDINAL, false).unwrap_or_default()
}

#[test]
fn language_gates() {
    for lang in [LANG_DA, LANG_DK, LANG_NO, LANG_NB, LANG_NN] {
        assert_eq!(and_word(lang), Some(DA_NO_AND), "{lang}");
        assert!(is_da_no(lang), "{lang}");
    }
    assert_eq!(and_word(LANG_SV), Some(SV_AND));
    assert_eq!(and_word("da_DK"), Some(DA_NO_AND));
    assert_eq!(and_word("de"), None);
    assert!(!is_da_no(LANG_SV));
    assert_eq!(base("nb-NO"), LANG_NB);
    assert!(unit_before_tens(LANG_DA) && unit_before_tens(LANG_DK));
    assert!(!unit_before_tens(LANG_NO) && !unit_before_tens(LANG_SV));
    assert_eq!(SV_RUN_WORDS, &[SV_AND]);
}

#[test]
fn ambiguous_ranks_compare_normalised() {
    let da = ambiguous_ranks(LANG_DA).unwrap();
    assert!(is_ambiguous_rank(da, &crate::normalize("første")));
    assert!(is_ambiguous_rank(da, &crate::normalize("anden")));
    assert!(!is_ambiguous_rank(da, &crate::normalize("tredje")));
    let sv = ambiguous_ranks(LANG_SV).unwrap();
    assert!(is_ambiguous_rank(sv, &crate::normalize("Första")));
    assert!(is_ambiguous_rank(sv, &crate::normalize("andra")));
    assert!(is_ambiguous_rank(
        ambiguous_ranks(LANG_NN).unwrap(),
        "andre"
    ));
    assert!(ambiguous_ranks("de").is_none());
}

#[test]
fn nordic_month_names() {
    assert!(is_month(LANG_NO, Some("desember")));
    assert!(is_month(LANG_DA, Some("Marts")));
    assert!(!is_month(LANG_DA, Some("mars")));
    assert!(!is_month(LANG_SV, None));
}

#[test]
fn number_word_helpers() {
    let c = da();
    assert_eq!(
        words("Fem-og-Tyve  kroner"),
        ["fem", "og", "tyve", "kroner"]
    );
    assert_eq!(int(&c, TO_CARDINAL, "tyve"), Some(BigInt::from(20)));
    assert_eq!(int(&c, TO_CARDINAL, "kroner"), None);
    assert!(in_range(&BigInt::from(5), 1, 9) && !in_range(&BigInt::from(10), 1, 9));
    assert!(is_unit(&c, "en") && is_unit(&c, "ni") && !is_unit(&c, "ti"));
    assert!(is_tens(&c, "tyve") && is_tens(&c, "halvfems"));
    assert!(!is_tens(&c, "ti") && !is_tens(&c, "femogtyve"));
    assert_eq!(scale_value(&c, "hundrede"), Some(BigInt::from(100)));
    assert_eq!(scale_value(&c, "tusind"), Some(BigInt::from(1000)));
    assert_eq!(scale_value(&c, "ti"), None);
    assert_eq!(scale_value(&c, "tohundrede"), None);
}

#[test]
fn scale_steps() {
    assert_eq!(next_scale(&BigInt::from(100)), BigInt::from(1000));
    assert_eq!(next_scale(&BigInt::from(1000)), BigInt::from(1_000_000));
    assert_eq!(place(&BigInt::from(0)), BigInt::from(1));
    assert_eq!(scale_group(&BigInt::from(1_000_200)), BigInt::from(100));
}

#[test]
fn own_number_or_rest_of_the_number() {
    let n = |v: i64| BigInt::from(v);
    // Below a hundred: a new number once it reaches the lowest digit.
    assert!(starts_own_number(&n(5), &n(6)));
    assert!(!starts_own_number(&n(20), &n(1)));
    // After a scale group: the same scale is a new number, a smaller one the rest.
    assert!(starts_own_number(&n(5000), &n(6000)));
    assert!(starts_own_number(&n(200), &n(300)));
    assert!(!starts_own_number(&n(2000), &n(300)));
    assert!(!starts_own_number(&n(1900), &n(90)));
    // A larger scale multiplies a hundreds group, never a thousand or more.
    assert!(!starts_own_number(&n(300), &n(50_000)));
    assert!(starts_own_number(&n(5000), &n(2_000_000)));
    assert!(larger_scale_joins(&n(1_000_200), &n(50_000)));
    assert!(!larger_scale_joins(&n(5000), &n(2_000_000)));
}

#[test]
fn da_unit_and_tens_merge_into_the_renderer_word() {
    let c = da();
    let ws = |t: &str| words(t);
    assert_eq!(
        merge_unit_and_tens(&c, DA_NO_AND, &ws("nitten hundrede fem og firs")),
        Some(vec![
            "nitten".to_string(),
            "hundrede".to_string(),
            "femogfirs".to_string()
        ])
    );
    assert_eq!(merge_unit_and_tens(&c, DA_NO_AND, &ws("fem og seks")), None);
    assert_eq!(merge_unit_and_tens(&c, DA_NO_AND, &ws("tyve og en")), None);
}

#[test]
fn run_heads_before_og_and_och() {
    let c = da();
    let sv = super::super::converter_for(LANG_SV);
    let s = |w: &str| Some(w.to_string());
    assert!(and_group_follows(&sv, LANG_SV, s("och"), s("fem")));
    assert!(!and_group_follows(&sv, LANG_SV, s("och"), s("barn")));
    assert!(!and_group_follows(&sv, LANG_SV, s("fem"), s("och")));
    assert!(!and_group_follows(&c, "de", s("og"), s("fem")));
    assert!(unit_and_tens_follow(
        &c,
        LANG_DA,
        "en",
        Some("og"),
        Some("tyve")
    ));
    assert!(unit_and_tens_follow(
        &c,
        LANG_DA,
        "én",
        Some("og"),
        Some("tyve")
    ));
    assert!(!unit_and_tens_follow(
        &c,
        LANG_DA,
        "en",
        Some("og"),
        Some("seks")
    ));
    let no = super::super::converter_for(LANG_NO);
    assert!(!unit_and_tens_follow(
        &no,
        LANG_NO,
        "fem",
        Some("og"),
        Some("tjue")
    ));
}

#[test]
fn read_and_groups_gates() {
    let c = da();
    let year = read_and_groups(&c, LANG_DA, TO_YEAR, "to tusind og tre hundrede");
    assert!(matches!(year, Some(W2nValue::Int(v)) if v == BigInt::from(2300)));
    assert!(read_and_groups(&c, LANG_DA, "ordinal", "to tusind og tre hundrede").is_none());
    assert!(read_and_groups(&c, LANG_DA, TO_CARDINAL, "to tusind tre hundrede").is_none());
    assert!(read_and_groups(&c, "de", TO_CARDINAL, "zwei og drei").is_none());
    assert!(read_and_groups(&c, LANG_DA, TO_CARDINAL, "og fem").is_none());
}

#[test]
fn and_splits_edges() {
    let c = da();
    // No og, an og at an edge, or a language without one: nothing to split.
    assert!(!and_splits(&c, LANG_DA, "fem tusind", &rest(&[])));
    assert!(!and_splits(&c, LANG_DA, "fem og", &rest(&[])));
    assert!(!and_splits(&c, "de", "fünf og sechs", &rest(&[])));
    // The article one needs a word after it, not a mark.
    assert!(!and_splits(&c, LANG_DA, "tusind og et", &rest(&[" ", ","])));
}

/// One sentence per rule family, end to end through the walker.
#[test]
fn rule_families_end_to_end() {
    // og / och joins one number (items 7).
    assert_eq!(sentence("nitten hundrede fem og firs", LANG_DA), "1985");
    assert_eq!(sentence("en og tyve kroner", LANG_DA), "21 kroner");
    assert_eq!(sentence("nittenhundre og nitti", LANG_NO), "1990");
    assert_eq!(sentence("hundra och fem", LANG_SV), "105");
    // Two groups of the same scale, the article after a thousand.
    assert_eq!(
        sentence("fem tusind og seks tusind", LANG_DA),
        "5000 og 6000"
    );
    assert_eq!(sentence("to hundre og tre hundre", LANG_NO), "200 og 300");
    assert_eq!(sentence("tusind og et par", LANG_DA), "1000 og et par");
    assert_eq!(sentence("i to tusind og en.", LANG_DA), "i 2001.");
    // First / other: a rank next to a month only (item 2).
    assert_eq!(sentence("for første gang", LANG_DA), "for første gang");
    assert_eq!(sentence("de andre barna", LANG_NO), "de andre barna");
    assert_eq!(sentence("den første maj", LANG_DA), "den 1. maj");
    assert_eq!(sentence("den første 2 maj", LANG_DA), "den første 2 maj");
    assert_eq!(sentence("i maj en dag", LANG_DA), "i maj en dag");
    // da ordinal period, de period not doubled (item 1).
    assert_eq!(sentence("på tredje sal", LANG_DA), "på 3. sal");
    assert_eq!(sentence("am dritten.", "de"), "am 3.");
}

#[test]
fn ordinal_figure_and_its_period() {
    use super::super::{ordinal_figures, ordinal_trailing};
    let n = BigInt::from(21);
    assert_eq!(
        ordinal_figures(LANG_DA, LANG_DA, &n, false).as_deref(),
        Some("21.")
    );
    assert_eq!(
        ordinal_figures(LANG_DK, LANG_DA, &n, false).as_deref(),
        Some("21.")
    );
    assert_eq!(ordinal_trailing(true, "3.", "."), "");
    assert_eq!(ordinal_trailing(true, "3.", "..."), "..");
    assert_eq!(ordinal_trailing(true, "3.", ","), ",");
    assert_eq!(ordinal_trailing(false, "3.", "."), ".");
    assert_eq!(ordinal_trailing(true, "3:e", "."), ".");
}
