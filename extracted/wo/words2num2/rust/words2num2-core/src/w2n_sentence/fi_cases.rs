//! fi: a compound cardinal inflected in every part ("kahdessakymmenessä", 20 in the
//! inessive) is written as its figures, a colon and the case ending ("20:ssä"), as
//! Finnish writes an inflected number (#5709).
//!
//! A one-word form ("viidessä", "sadalla") is already cut by the token pass's fi
//! case endings (`tokens::suffix_cut`). A compound is not: every part takes the
//! case ending and its own oblique stem (kaksi -> kahde-, kymmenen -> kymmene-,
//! tuhat -> tuhanne-), so the word holds no nominative number to cut. This pass
//! reads such a word part by part in one case, rebuilds the nominative compound
//! ("kaksikymmentä"), checks that the reader takes it, and writes the figures.

use num_bigint::BigInt;

use super::W2nValue;
use crate::constants::LANG_FI as FI;

/// The grammatical cases of [`Element::forms`], in this order.
const CASES: usize = 10;
/// Index of the partitive in [`Element::forms`]: its written ending is per element.
const PARTITIVE: usize = 1;
/// How many letters of the last part's form are written after the colon, per case:
/// genitive "20:n", inessive "20:ssä", elative "20:stä", adessive "20:llä",
/// ablative "20:ltä", allative "20:lle", essive "20:nä", translative "20:ksi",
/// illative "20:een" (the partitive is per element).
const WRITTEN_LEN: [usize; CASES] = [1, 0, 3, 3, 3, 3, 3, 2, 3, 3];

#[derive(Clone, Copy, PartialEq, Eq)]
enum Kind {
    Unit,
    Ten,
    Hundred,
    Thousand,
}

/// One part of a compound number: its nominative alone and after a multiplier
/// ("kymmenen" / "kaksikymmentä"), and its inflected forms in the order genitive,
/// partitive, inessive, elative, adessive, ablative, allative, essive, translative,
/// illative, with the partitive's written ending.
struct Element {
    kind: Kind,
    alone: &'static str,
    multiplied: &'static str,
    forms: [&'static str; CASES],
    partitive_written: &'static str,
}

const fn unit(
    alone: &'static str,
    forms: [&'static str; CASES],
    partitive_written: &'static str,
) -> Element {
    Element {
        kind: Kind::Unit,
        alone,
        multiplied: alone,
        forms,
        partitive_written,
    }
}

/// The parts of a Finnish compound cardinal. Six reads through "kuude-" / "kuute-"
/// only: "kuusessa" (in the spruce) is not a number.
const ELEMENTS: &[Element] = &[
    unit(
        "yksi",
        [
            "yhden", "yhtä", "yhdessä", "yhdestä", "yhdellä", "yhdeltä", "yhdelle", "yhtenä",
            "yhdeksi", "yhteen",
        ],
        "tä",
    ),
    unit(
        "kaksi",
        [
            "kahden", "kahta", "kahdessa", "kahdesta", "kahdella", "kahdelta", "kahdelle",
            "kahtena", "kahdeksi", "kahteen",
        ],
        "ta",
    ),
    unit(
        "kolme",
        [
            "kolmen", "kolmea", "kolmessa", "kolmesta", "kolmella", "kolmelta", "kolmelle",
            "kolmena", "kolmeksi", "kolmeen",
        ],
        "a",
    ),
    unit(
        "neljä",
        [
            "neljän",
            "neljää",
            "neljässä",
            "neljästä",
            "neljällä",
            "neljältä",
            "neljälle",
            "neljänä",
            "neljäksi",
            "neljään",
        ],
        "ää",
    ),
    unit(
        "viisi",
        [
            "viiden",
            "viittä",
            "viidessä",
            "viidestä",
            "viidellä",
            "viideltä",
            "viidelle",
            "viitenä",
            "viideksi",
            "viiteen",
        ],
        "tä",
    ),
    unit(
        "kuusi",
        [
            "kuuden", "kuutta", "kuudessa", "kuudesta", "kuudella", "kuudelta", "kuudelle",
            "kuutena", "kuudeksi", "kuuteen",
        ],
        "ta",
    ),
    unit(
        "seitsemän",
        [
            "seitsemän",
            "seitsemää",
            "seitsemässä",
            "seitsemästä",
            "seitsemällä",
            "seitsemältä",
            "seitsemälle",
            "seitsemänä",
            "seitsemäksi",
            "seitsemään",
        ],
        "ää",
    ),
    unit(
        "kahdeksan",
        [
            "kahdeksan",
            "kahdeksaa",
            "kahdeksassa",
            "kahdeksasta",
            "kahdeksalla",
            "kahdeksalta",
            "kahdeksalle",
            "kahdeksana",
            "kahdeksaksi",
            "kahdeksaan",
        ],
        "aa",
    ),
    unit(
        "yhdeksän",
        [
            "yhdeksän",
            "yhdeksää",
            "yhdeksässä",
            "yhdeksästä",
            "yhdeksällä",
            "yhdeksältä",
            "yhdeksälle",
            "yhdeksänä",
            "yhdeksäksi",
            "yhdeksään",
        ],
        "ää",
    ),
    Element {
        kind: Kind::Ten,
        alone: "kymmenen",
        multiplied: "kymmentä",
        forms: [
            "kymmenen",
            "kymmentä",
            "kymmenessä",
            "kymmenestä",
            "kymmenellä",
            "kymmeneltä",
            "kymmenelle",
            "kymmenenä",
            "kymmeneksi",
            "kymmeneen",
        ],
        partitive_written: "tä",
    },
    Element {
        kind: Kind::Hundred,
        alone: "sata",
        multiplied: "sataa",
        forms: [
            "sadan", "sataa", "sadassa", "sadasta", "sadalla", "sadalta", "sadalle", "satana",
            "sadaksi", "sataan",
        ],
        partitive_written: "aa",
    },
    Element {
        kind: Kind::Thousand,
        alone: "tuhat",
        multiplied: "tuhatta",
        forms: [
            "tuhannen",
            "tuhatta",
            "tuhannessa",
            "tuhannesta",
            "tuhannella",
            "tuhannelta",
            "tuhannelle",
            "tuhantena",
            "tuhanneksi",
            "tuhanteen",
        ],
        partitive_written: "ta",
    },
];

/// The uninflected teen ending: "viidessätoista" is 15 in the inessive.
const TEEN: &str = "toista";

/// A word read part by part in one case: the nominative it rebuilds, the written
/// ending of its last part and how many parts it has.
fn read_parts(word: &str, case: usize) -> Option<(String, String, usize)> {
    let mut rest = word;
    let mut nominative = String::new();
    let mut prev: Option<Kind> = None;
    let mut parts = 0usize;
    let mut written = String::new();
    while !rest.is_empty() {
        if prev == Some(Kind::Unit) && rest.starts_with(TEEN) {
            nominative.push_str(TEEN);
            rest = &rest[TEEN.len()..];
            parts += 1;
            prev = None; // a teen takes no multiplier after it but a scale
            continue;
        }
        // The longest form first: "kahdeksassa" before "kahdessa" never clash, but
        // "kymmenen" (genitive) is a prefix of "kymmenenä" (essive).
        let (el, form) = ELEMENTS
            .iter()
            .map(|el| (el, el.forms[case]))
            .filter(|(_, f)| rest.starts_with(f))
            .max_by_key(|(_, f)| f.len())?;
        let multiplied = match el.kind {
            Kind::Unit => false,
            Kind::Ten | Kind::Hundred => prev == Some(Kind::Unit),
            Kind::Thousand => prev.is_some() || parts > 0,
        };
        nominative.push_str(if multiplied { el.multiplied } else { el.alone });
        written = if case == PARTITIVE {
            el.partitive_written.to_string()
        } else {
            let chars: Vec<char> = form.chars().collect();
            chars[chars.len().saturating_sub(WRITTEN_LEN[case])..]
                .iter()
                .collect()
        };
        rest = &rest[form.len()..];
        // The reader takes the thousands as their own word: "tuhat kolmesataa",
        // never "tuhatkolmesataa".
        if el.kind == Kind::Thousand && !rest.is_empty() {
            nominative.push(' ');
        }
        parts += 1;
        prev = Some(el.kind);
    }
    (parts > 0).then_some((nominative, written, parts))
}

/// The value of a nominative the reader takes as a positive number.
fn value(nominative: &str) -> Option<BigInt> {
    match super::base_convert(FI, nominative, false) {
        Ok(W2nValue::Int(n)) if n > BigInt::from(0) => Some(n),
        _ => None,
    }
}

/// The lowest place a positive number fills: 20 -> 10, 120 -> 10, 100 -> 100.
/// A part written after it in the same compound is smaller ("kaksikymmentä viisi").
fn lowest_place(n: &BigInt) -> BigInt {
    let ten = BigInt::from(10);
    let zero = BigInt::from(0);
    let mut place = BigInt::from(1);
    while n % (&place * &ten) == zero {
        place *= &ten;
    }
    place
}

/// One token of the sentence: its lower-case letters, or `None` when it holds
/// anything else, and whether a mark follows it ("kolmessa," ends a run).
fn letters(tok: &str) -> (Option<String>, bool) {
    let core = tok.trim_end_matches(|c: char| !c.is_alphanumeric());
    let lower = core.to_lowercase();
    let ok = !lower.is_empty() && lower.chars().all(char::is_alphabetic);
    (ok.then_some(lower), core.len() != tok.len())
}

/// The number that starts at `toks[0]` in one case: one compound word, or a compound
/// spoken in several words ("kahdenkymmenen viiden", 25 in the genitive), each word
/// a lower place of the one before it. Returns the figures and how many tokens they
/// replace; `None` leaves the first token to the walk.
/// `lettered` holds each token's [`letters`], computed once for every case.
fn read_run(
    toks: &[&str],
    lettered: &[(Option<String>, bool)],
    case: usize,
) -> Option<(String, usize)> {
    let (first, first_marked) = &lettered[0];
    let mut marked = *first_marked;
    // Borrowed: almost every word is no number and read_parts rejects it at once.
    let first = first.as_deref()?;
    let (nominative, mut written, mut parts) = read_parts(first, case)?;
    // "sataa" alone is the verb "it rains" ("sataa yhtä paljon", it rains as much):
    // as in the walk (#835), it never opens a number, only continues one.
    if parts == 1 && first == RAINS {
        return None;
    }
    let mut total = value(&nominative)?;
    let mut last = total.clone();
    let mut joined = first.to_string();
    let mut used = 1;
    while !marked && used < toks.len().min(MAX_RUN) {
        let (Some(next), next_marked) = &lettered[used] else {
            break;
        };
        let Some((next_nom, next_written, next_parts)) = read_parts(next, case) else {
            break;
        };
        let Some(next_value) = value(&next_nom) else {
            break;
        };
        if next_value >= lowest_place(&last) {
            // Another number in the same case that is no part of this one
            // ("kahdenkymmenen kolmenkymmenen", a range): this one ends here and
            // the next token starts its own.
            break;
        }
        total += &next_value;
        last = next_value;
        joined.push_str(next);
        written = next_written;
        parts += next_parts;
        marked = *next_marked;
        used += 1;
    }
    if parts < 2 {
        return None;
    }
    // seitsemän, kahdeksan, yhdeksän: the genitive is spelled as the nominative, so
    // "kahdeksantoista" (18) reads as a genitive; words that are their own
    // nominative are left to the walk ("18", not "18:n").
    let (nominative, _, _) = read_parts(&joined, case)?;
    if nominative == joined || value(&nominative)? != total {
        return None;
    }
    let tail = &toks[used - 1][toks[used - 1]
        .trim_end_matches(|c: char| !c.is_alphanumeric())
        .len()..];
    Some((format!("{total}:{written}{tail}"), used))
}

/// `text` with every Finnish compound cardinal inflected in all its parts written as
/// figures + ":" + the case ending ("kahdessakymmenessä" -> "20:ssä", "kahdenkymmenen
/// viiden" -> "25:n"); `None` when there is none, or `lang` is not fi.
pub(crate) fn fi_case_compounds(text: &str, lang: &str) -> Option<String> {
    if lang.split(['_', '-']).next() != Some(FI) {
        return None;
    }
    let toks: Vec<&str> = text.split(' ').collect();
    let mut out: Vec<String> = Vec::with_capacity(toks.len());
    let mut changed = false;
    let lettered: Vec<(Option<String>, bool)> = toks.iter().map(|t| letters(t)).collect();
    let mut i = 0;
    while i < toks.len() {
        let long_enough = lettered[i]
            .0
            .as_ref()
            .is_some_and(|w| w.chars().count() >= MIN_PART_CHARS);
        let read = long_enough
            .then(|| (0..CASES).find_map(|case| read_run(&toks[i..], &lettered[i..], case)))
            .flatten();
        match read {
            Some((figures, used)) => {
                out.push(figures);
                changed = true;
                i += used;
            }
            None => {
                out.push(toks[i].to_string());
                i += 1;
            }
        }
    }
    changed.then(|| out.join(" "))
}

/// The partitive of "sata" (100), also the verb "it rains".
const RAINS: &str = "sataa";
/// The most words one spoken compound takes: thousands, hundreds, tens and units.
const MAX_RUN: usize = 4;
/// The shortest number form that starts a run ("yhtä", "sata").
const MIN_PART_CHARS: usize = 4;

#[cfg(test)]
mod tests {
    use super::fi_case_compounds;

    #[test]
    fn compounds_inflected_in_every_part() {
        let f = |t: &str| fi_case_compounds(t, "fi");
        assert_eq!(f("kahdessakymmenessä").as_deref(), Some("20:ssä"));
        assert_eq!(f("kahdenkymmenen").as_deref(), Some("20:n"));
        assert_eq!(f("kahtakymmentä").as_deref(), Some("20:tä"));
        assert_eq!(f("viidessätoista").as_deref(), Some("15:ssä"));
        assert_eq!(f("kolmessa"), None);
        assert_eq!(f("kuusessa"), None);
        assert_eq!(f("kahdeksantoista"), None);
        assert_eq!(fi_case_compounds("kahdessakymmenessä", "et"), None);
    }

    #[test]
    fn compound_spoken_in_several_words() {
        let f = |t: &str| fi_case_compounds(t, "fi");
        assert_eq!(
            f("kahdenkymmenen viiden euron").as_deref(),
            Some("25:n euron")
        );
        assert_eq!(f("sadassa kahdessakymmenessä").as_deref(), Some("120:ssä"));
        assert_eq!(
            f("kahdessakymmenessä, kolmessa").as_deref(),
            Some("20:ssä, kolmessa")
        );
        assert_eq!(f("kolmessa viidessä"), None);
        assert_eq!(f("huomenna sataa yhtä paljon"), None);
    }
}
