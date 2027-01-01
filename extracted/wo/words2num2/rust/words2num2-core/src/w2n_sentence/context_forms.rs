//! Number forms read with the words around them, respelled before the walk
//! into the words the walk reads (#7257, gladia-4's Arabic and halves rules):
//!
//! - ar dual in construct before a noun: "ألفا دولار" = 2000, "مليونا شخص" =
//!   2000000. Alone ("ربح ألفا"), after a count ("عشرون ألفا") or before another
//!   number word ("ألفا وخمسمئة") it is the singular accusative, as before;
//! - ar short feminine units that are also nouns, counting a noun: "ست سنوات" =
//!   6, but "ست البيت" (the lady of the house), "خمس السكان" (a fifth of the
//!   population) and "يا ست" stay words (`w2n_forms` reads them only inside a
//!   longer number);
//! - ar half or quarter of a scale word: "مليون ونصف" = 1500000, "ألف ونصف" =
//!   1500, "مليون ونصف المليون", "نصف مليون" = 500000, "ربع مليون" = 250000. A
//!   half of a smaller number ("ثلاثة ونصف") is not whole and stays;
//! - ar figures after a scale group, below its scale: "ألف و500" = 1500,
//!   also before a smaller scale word: "3 ملايين و500 ألف" = 3500000;
//! - ar two units joined by "و" are two numbers: "ثلاثة وأربعة" = "3 و4";
//! - ro a scale of millions and a half: "două milioane și jumătate" = 2500000;
//! - ro ordinals after their article, the first of a month, glued tens and
//!   hyphenated ranges (`ro_forms`);
//! - fr of Belgium and Switzerland: "septante", "huitante", "nonante" and
//!   their units (`fr_forms`).
//!
//! A respelled span is the renderer's spelling of its value, which the walk
//! reads back whole.

use crate::constants::{
    LANG_AR, LANG_FR, LANG_RO, RO_AND_WORD, RO_HALF_WORD, TO_CARDINAL, TO_ORDINAL,
};
use num_bigint::BigInt;
use std::collections::HashMap;
use std::sync::{OnceLock, RwLock};

mod fr_forms;
mod ro_forms;

/// ar dual in construct (the ن dropped before a noun) -> the plain dual.
const AR_DUAL_CONSTRUCTS: &[(&str, &str)] = &[
    ("ألفا", "ألفان"),
    ("مليونا", "مليونان"),
    ("مليارا", "ملياران"),
];

/// ar short feminine units that are also nouns: ست (lady), سبع (lion, a
/// seventh), خمس / تسع / عشر (a fifth, a ninth, a tenth) -> the full form.
const AR_NOUN_HOMOGRAPHS: &[(&str, &str)] = &[
    ("ست", "ستة"),
    ("سبع", "سبعة"),
    ("خمس", "خمسة"),
    ("تسع", "تسعة"),
    ("عشر", "عشرة"),
];

/// Prepositions and particles that follow a singular accusative scale word
/// ("خسر مليونا في البورصة", "ربح ألفا من الدولارات", "دفع ألفا ثم غادر"): no
/// noun, so the scale word before them is no dual.
const AR_FUNCTION_WORDS: &[&str] = &[
    "في", "من", "على", "إلى", "الى", "عن", "مع", "ثم", "أو", "او", "قد", "لا", "لم", "لن", "منذ",
    "حتى", "بين", "عند", "قبل", "بعد", "خلال", "فقط", "أن", "إن", "كل", "هذا", "هذه", "ذلك",
];

/// The vocative: "يا ست" is "madam".
const AR_VOCATIVE: &str = "يا";
const AR_ARTICLE: &str = "ال";
const AR_CONJUNCTION: &str = "و";
/// "and a half", glued, after a scale word.
const AR_AND_HALF: &str = "ونصف";
/// A fraction before a singular scale word, with its denominator.
const AR_SCALE_FRACTIONS: &[(&str, i64)] = &[("نصف", HALF), ("ربع", QUARTER)];
/// The units of the compound ordinals 11th and 21st..91st the ordinal table
/// does not read alone ("الحادي عشر").
const AR_COMPOUND_ORDINAL_UNITS: &[&str] = &["حادي", "حادية"];
/// The masculine heads of the teen 12, which no table reads alone: "عشر"
/// after one is the ten of the teen ("مائة واثنا عشر" = 112), no "tenth"
/// (#12595). "أحد" reads as a number already, and the feminine heads take
/// "عشرة", which is never respelled.
const AR_TEEN_HEADS: &[&str] = &["اثنا", "اثني"];

/// Length and position of the long vowel of a plural of the pattern أفعال
/// (ألوان, ألعاب) once its hamza is folded: it then starts like a definite
/// noun ("الوان"), but a number counts it ("سبع ألوان" = 7).
const AFAAL_LENGTH: usize = 5;
const AFAAL_ALEF_INDEX: usize = 3;
const ALEF: char = 'ا';

/// Units are 1 up to this, excluded: "ثلاثة وأربعة" joins two of them.
const AR_UNITS_END: i64 = 10;
/// Marks that may wrap a unit of a pair, "(خمسة) و«ستة»".
const AR_UNIT_WRAPPERS: &str = "()«»\"'“”";

const HALF: i64 = 2;
const QUARTER: i64 = 4;
/// The smallest scale word a half or a quarter applies to: ar ألف (a half of
/// a hundred, 50, is no scale fraction gladia-4 reads), ro a million, as es
/// and fr ("un million et demi", `fold_scale_half`).
const AR_MIN_SCALE: i64 = 1_000;
const RO_MIN_SCALE: i64 = 1_000_000;
/// The singular scale words a fraction may divide: ألف, مليون, مليار.
const AR_SINGULAR_SCALES: &[i64] = &[1_000, 1_000_000, 1_000_000_000];

/// One whitespace-separated word of the text: its byte span and its parts.
struct Word<'a> {
    start: usize,
    end: usize,
    lead: &'a str,
    core: &'a str,
    trail: &'a str,
    /// The core, normalized once.
    norm: String,
}

impl Word<'_> {
    fn norm(&self) -> &str {
        &self.norm
    }
}

fn words(text: &str) -> Vec<Word<'_>> {
    let mut out = Vec::new();
    let mut at = 0;
    for tok in text.split(char::is_whitespace) {
        let start = at;
        at += tok.len()
            + text[start + tok.len()..]
                .chars()
                .next()
                .map_or(0, char::len_utf8);
        if tok.is_empty() {
            continue;
        }
        let core_start = tok.find(char::is_alphanumeric).unwrap_or(tok.len());
        let core_end = tok.rfind(char::is_alphanumeric).map_or(core_start, |k| {
            k + tok[k..].chars().next().map_or(0, char::len_utf8)
        });
        out.push(Word {
            start,
            end: start + tok.len(),
            lead: &tok[..core_start],
            core: &tok[core_start..core_end.max(core_start)],
            trail: &tok[core_end.max(core_start)..],
            norm: crate::normalize(&tok[core_start..core_end.max(core_start)]),
        });
    }
    out
}

/// `s` (one of this module's constants) normalized, once per constant: the
/// rules compare every word of a text against them.
fn n(s: &'static str) -> &'static str {
    static C: OnceLock<RwLock<HashMap<&'static str, &'static str>>> = OnceLock::new();
    let c = C.get_or_init(Default::default);
    if let Some(v) = c.read().unwrap().get(s) {
        return v;
    }
    let v: &'static str = Box::leak(crate::normalize(s).into_boxed_str());
    c.write().unwrap().insert(s, v);
    v
}

fn base(lang: &str) -> &str {
    lang.split(['_', '-']).next().unwrap_or(lang)
}

/// The renderer's cardinal of `v`.
fn render(lang: &str, v: i64) -> Option<String> {
    num2words2_core::get_lang_by_key(lang)?
        .to_cardinal(&BigInt::from(v))
        .ok()
}

fn is_number(lang: &str, core: &str) -> bool {
    !core.is_empty() && super::words2num(core, lang, TO_CARDINAL).is_ok()
}

/// The value of a scale word (ar "ألف", "آلاف", "ملايين"; ro "milioane") of at
/// least `min`.
fn scale_value(lang: &str, w: &Word, min: i64) -> Option<i64> {
    let crate::w2n_lang_en::W2nValue::Int(v) = super::words2num(w.core, lang, TO_CARDINAL).ok()?
    else {
        return None;
    };
    let v = i64::try_from(v).ok()?;
    (v >= min && crate::is_power_of_ten(v)).then_some(v)
}

/// Is `v`'s singular scale word spelt `norm` (ar "مليون", not "ملايين")?
fn is_singular_scale(lang: &str, v: i64, norm: &str) -> bool {
    render(lang, v).is_some_and(|r| crate::normalize(&r) == norm)
}

/// The respelled text, `None` when nothing changes.
pub(crate) fn respell(text: &str, lang: &str) -> Option<String> {
    // The language first: no other language pays for the word list.
    let regional = lang.contains(['_', '-']);
    let lang = base(lang);
    let edits = match lang {
        LANG_AR => ar_edits(lang, &words(text)),
        LANG_RO => ro_edits(lang, &words(text)),
        // fr_BE / fr_CH read their own tens already (num2words2's tables).
        LANG_FR if !regional && fr_forms::has_regional_tens(text) => {
            fr_forms::fr_edits(lang, &words(text))
        }
        _ => return None,
    };
    if edits.is_empty() {
        return None;
    }
    let mut out = String::with_capacity(text.len());
    let mut at = 0;
    for (start, end, with) in edits {
        out.push_str(&text[at..start]);
        out.push_str(&with);
        at = end;
    }
    out.push_str(&text[at..]);
    Some(out)
}

/// One edit: the byte span it replaces and its text.
type Edit = (usize, usize, String);

fn ar_edits(lang: &str, ws: &[Word]) -> Vec<Edit> {
    let mut edits = Vec::new();
    let mut i = 0;
    while i < ws.len() {
        let consumed = ar_half_after_scale(lang, ws, i, &mut edits)
            .or_else(|| ar_fraction_of_scale(lang, ws, i, &mut edits))
            .or_else(|| ar_figure_after_scale(lang, ws, i, &mut edits))
            .or_else(|| ar_dual_before_noun(lang, ws, i, &mut edits))
            .or_else(|| ar_counting_homograph(lang, ws, i, &mut edits))
            .or_else(|| ar_conjoined_units(lang, ws, i, &mut edits));
        i += consumed.unwrap_or(1);
    }
    edits
}

/// Is `ws[i]` glued to `ws[i + 1]`, nothing but a space between?
fn tight(ws: &[Word], i: usize) -> bool {
    ws.get(i + 1)
        .is_some_and(|n| ws[i].trail.is_empty() && n.lead.is_empty())
}

/// "مليون ونصف [المليون]" -> "مليون وخمسمائة ألف". Returns the words consumed
/// from `ws[i]` (the scale word).
fn ar_half_after_scale(lang: &str, ws: &[Word], i: usize, edits: &mut Vec<Edit>) -> Option<usize> {
    // The cheap test first: almost no word is followed by "ونصف".
    let half = ws
        .get(i + 1)
        .filter(|h| tight(ws, i) && h.norm() == n(AR_AND_HALF))?;
    let scale = ws[i]
        .lead
        .is_empty()
        .then(|| scale_value(lang, &ws[i], AR_MIN_SCALE))
        .flatten()?;
    let mut last = i + 1;
    // The scale word said again: "ونصف المليون", "ونصف مليون".
    if let Some(echo) = ws.get(i + 2).filter(|_| tight(ws, i + 1)) {
        let norm = echo.norm();
        let bare = norm.strip_prefix(AR_ARTICLE).unwrap_or(&norm);
        if is_singular_scale(lang, scale, bare) {
            last = i + 2;
        }
    }
    let with = format!(
        "{}{AR_CONJUNCTION}{}{}",
        half.lead,
        render(lang, scale / HALF)?,
        ws[last].trail
    );
    edits.push((half.start, ws[last].end, with));
    Some(last + 1 - i)
}

/// "نصف مليون" -> "خمسمائة ألف", "ربع مليون" -> "مئتان وخمسون ألف": a
/// fraction of a singular scale word.
fn ar_fraction_of_scale(lang: &str, ws: &[Word], i: usize, edits: &mut Vec<Edit>) -> Option<usize> {
    let w = &ws[i];
    let norm = w.norm();
    let den = AR_SCALE_FRACTIONS
        .iter()
        .find(|(f, _)| n(f) == norm)
        .map(|&(_, d)| d)?;
    let next = ws
        .get(i + 1)
        .filter(|_| w.lead.is_empty() && tight(ws, i))?;
    let next_norm = next.norm();
    let scale = AR_SINGULAR_SCALES
        .iter()
        .copied()
        .find(|&s| is_singular_scale(lang, s, &next_norm))?;
    let with = format!("{}{}", render(lang, scale / den)?, next.trail);
    edits.push((w.start, next.end, with));
    Some(2)
}

/// "ألف و500" -> "ألف وخمسمائة": figures glued to "و" after a scale word,
/// below that scale. Figures before another scale word ("مليون و200 ألف")
/// are the figures-before-a-scale rule's.
fn ar_figure_after_scale(
    lang: &str,
    ws: &[Word],
    i: usize,
    edits: &mut Vec<Edit>,
) -> Option<usize> {
    let fig = ws.get(i + 1).filter(|_| tight(ws, i))?;
    let digits = fig.core.strip_prefix(AR_CONJUNCTION)?;
    if digits.is_empty() || !digits.bytes().all(|b| b.is_ascii_digit()) {
        return None;
    }
    let scale = ws[i]
        .lead
        .is_empty()
        .then(|| scale_value(lang, &ws[i], AR_MIN_SCALE))
        .flatten()?;
    let v: i64 = digits.parse().ok().filter(|&v| v > 0 && v < scale)?;
    // A scale word after the figure: "3 ملايين و500 ألف" is 3500000 when that
    // scale is smaller and the group stays below the first scale; another
    // scale word ("ألف و2 مليون") is no part of this number.
    if let Some(next) = ws
        .get(i + 2)
        .filter(|_| tight(ws, i + 1))
        .and_then(|n| scale_value(lang, n, AR_MIN_SCALE))
    {
        if next >= scale || v.checked_mul(next).is_none_or(|g| g >= scale) {
            return None;
        }
    }
    let with = format!(
        "{}{AR_CONJUNCTION}{}{}",
        fig.lead,
        render(lang, v)?,
        fig.trail
    );
    edits.push((fig.start, fig.end, with));
    Some(2)
}

/// The value of a unit said as a word, 1..9 ("ثلاثة", "ستة").
fn unit_value(lang: &str, core: &str) -> Option<i64> {
    if core.is_empty() || !core.chars().all(char::is_alphabetic) {
        return None;
    }
    match super::words2num(core, lang, TO_CARDINAL).ok()? {
        crate::w2n_lang_en::W2nValue::Int(v) => i64::try_from(v)
            .ok()
            .filter(|v| (1..AR_UNITS_END).contains(v)),
        _ => None,
    }
}

/// "ثلاثة وأربعة" -> "3 و4", "(خمسة) و«ستة»" -> "(5) و«6»", "خمسة وستة
/// وسبعة" -> "5 و6 و7": units joined by "و" are a list of numbers (a compound
/// joins a unit and a tens, "ثلاثة وعشرون"), and the walk neither reads a
/// unit glued to "و" nor, before one, a short feminine unit ("ست", "خمس").
/// Every unit of the chain is written in figures. Brackets and quotes may
/// wrap any; another mark ends the chain, and a number word after its last
/// unit ("وأربعة عشر", "وأربعة آلاف") leaves it to the walk. Returns the
/// words consumed.
fn ar_conjoined_units(lang: &str, ws: &[Word], i: usize, edits: &mut Vec<Edit>) -> Option<usize> {
    let wrapper = |s: &str| s.chars().all(|c| AR_UNIT_WRAPPERS.contains(c));
    // The glued "و" and its wrappers stripped: (offset of the unit, the unit).
    let bare = |w: &Word| -> Option<(usize, String)> {
        let rest = w.core.strip_prefix(AR_CONJUNCTION)?;
        let inner = rest.trim_start_matches(|c| AR_UNIT_WRAPPERS.contains(c));
        Some((w.core.len() - inner.len(), inner.to_owned()))
    };
    // The cheap test first: the next word is glued to "و".
    let first = &ws[i];
    ws.get(i + 1)
        .filter(|n| wrapper(first.trail) && wrapper(n.lead))
        .and_then(bare)?;
    // The first word is a unit itself ("واحد" opens with the letter of "و").
    unit_value(lang, first.core)?;
    let mut units = vec![(first.start + first.lead.len(), first.core.to_owned())];
    let mut last = i;
    while let Some((off, inner)) = ws
        .get(last + 1)
        .filter(|n| wrapper(ws[last].trail) && wrapper(n.lead))
        .and_then(|n| bare(n).map(|(o, u)| (n.start + n.lead.len() + o, u)))
        // The chain ends at the first word that is no unit ("وذهبت").
        .filter(|(_, u)| unit_value(lang, u).is_some())
    {
        units.push((off, inner));
        last += 1;
    }
    if last == i {
        return None;
    }
    let after_number = ws
        .get(last + 1)
        .is_some_and(|after| tight(ws, last) && is_number(lang, after.core));
    if after_number {
        return None;
    }
    let values: Vec<i64> = units
        .iter()
        .map(|(_, u)| unit_value(lang, u))
        .collect::<Option<_>>()?;
    for ((start, unit), v) in units.iter().zip(values) {
        edits.push((*start, start + unit.len(), v.to_string()));
    }
    Some(last + 1 - i)
}

/// "ألفا دولار" -> "ألفان دولار": the dual in construct before a noun.
fn ar_dual_before_noun(lang: &str, ws: &[Word], i: usize, edits: &mut Vec<Edit>) -> Option<usize> {
    let w = &ws[i];
    let norm = w.norm();
    let (_, dual) = AR_DUAL_CONSTRUCTS.iter().find(|(c, _)| n(c) == norm)?;
    let next = ws
        .get(i + 1)
        .filter(|_| w.lead.is_empty() && tight(ws, i))?;
    let after_conj = next.core.strip_prefix(AR_CONJUNCTION).unwrap_or("");
    let noun = !next.core.is_empty()
        && next.core.chars().all(char::is_alphabetic)
        && !AR_FUNCTION_WORDS.iter().any(|f| n(f) == next.norm())
        && !is_number(lang, next.core)
        && !is_number(lang, after_conj);
    let after_count = i > 0 && is_number(lang, ws[i - 1].core);
    if !noun || after_count {
        return None;
    }
    edits.push((w.start, w.end, format!("{}{dual}{}", w.lead, w.trail)));
    Some(1)
}

/// "ست سنوات" -> "ستة سنوات": a short feminine unit that is also a noun,
/// read where it counts one. It stays a noun after "يا" and before a definite
/// noun ("ست البيت", "خمس السكان"), a plural أفعال excepted ("سبع ألوان"); inside
/// a number ("ست آلاف", "خمس عشرة", "التاسع عشر") the walk reads it as it is.
fn ar_counting_homograph(
    lang: &str,
    ws: &[Word],
    i: usize,
    edits: &mut Vec<Edit>,
) -> Option<usize> {
    let w = &ws[i];
    let norm = w.norm();
    let (_, full) = AR_NOUN_HOMOGRAPHS.iter().find(|(h, _)| n(h) == norm)?;
    if !w.lead.is_empty() {
        return None;
    }
    if let Some(prev) = i.checked_sub(1).map(|k| &ws[k]) {
        let prev_norm = prev.norm();
        let bare = prev_norm.strip_prefix(AR_ARTICLE).unwrap_or(&prev_norm);
        // The number may carry the conjunction: "مائة واثنا عشر".
        let unjoined = prev_norm
            .strip_prefix(n(AR_CONJUNCTION))
            .unwrap_or(&prev_norm);
        if prev_norm == n(AR_VOCATIVE)
            || is_number(lang, prev.core)
            || AR_TEEN_HEADS.iter().any(|h| n(h) == unjoined)
            || super::words2num(bare, lang, TO_ORDINAL).is_ok()
            || AR_COMPOUND_ORDINAL_UNITS.iter().any(|u| n(u) == bare)
        {
            return None;
        }
    }
    if let Some(next) = ws.get(i + 1).filter(|_| tight(ws, i)) {
        let next_norm = next.norm();
        let afaal = next_norm.chars().count() == AFAAL_LENGTH
            && next_norm.chars().nth(AFAAL_ALEF_INDEX) == Some(ALEF);
        if is_number(lang, next.core) || (next_norm.starts_with(AR_ARTICLE) && !afaal) {
            return None;
        }
    }
    edits.push((w.start, w.end, format!("{}{full}{}", w.lead, w.trail)));
    Some(1)
}

fn ro_edits(lang: &str, ws: &[Word]) -> Vec<Edit> {
    let raw: Vec<&str> = ws.iter().map(|w| w.core).collect();
    let mut edits = Vec::new();
    let mut i = 0;
    while i < ws.len() {
        let consumed = ro_forms::ordinal_after_article(lang, ws, i, &mut edits)
            .or_else(|| ro_forms::first_before_month(ws, i, &mut edits))
            .or_else(|| ro_forms::glued_tens(lang, ws, i, &mut edits))
            .or_else(|| ro_forms::hyphen_range(lang, ws, i, &mut edits))
            .or_else(|| ro_half_after_scale(lang, ws, &raw, i, &mut edits));
        i += consumed.unwrap_or(1);
    }
    edits
}

/// "două milioane și jumătate" -> "două milioane și cinci sute de mii": the
/// half ends the quantity, as `fold_scale_half` checks it for es and fr ("și
/// jumătate de euro", not "și jumătate oră").
fn ro_half_after_scale(
    lang: &str,
    ws: &[Word],
    raw: &[&str],
    i: usize,
    edits: &mut Vec<Edit>,
) -> Option<usize> {
    ws.get(i + 1)
        .filter(|a| tight(ws, i) && a.norm() == n(RO_AND_WORD))?;
    let half = ws
        .get(i + 2)
        .filter(|h| tight(ws, i + 1) && h.norm() == n(RO_HALF_WORD))?;
    let scale = scale_value(lang, &ws[i], RO_MIN_SCALE)?;
    if !super::half_ends(raw, i + 3, half.trail, lang, true) {
        return None;
    }
    edits.push((
        half.start,
        half.end,
        format!("{}{}{}", half.lead, render(lang, scale / HALF)?, half.trail),
    ));
    Some(3)
}

#[cfg(test)]
mod tests {
    use super::respell;

    fn sent(lang: &str, text: &str) -> String {
        super::super::words2num_sentence(text, lang, "cardinal", false).unwrap()
    }

    #[test]
    fn ar_scale_guards_and_unit_pair_limits_7257() {
        // A larger scale after the figure is left alone.
        assert_eq!(sent("ar", "ألف و2 مليون"), "1000 و2 مليون");
        // The figure times the smaller scale reaches the first: left as before.
        assert_eq!(respell("ألف و500 ألف", "ar"), None);
        // A mark between the units ends the pair.
        assert_eq!(respell("ثلاثة، وأربعة", "ar"), None);
        // Ten is no unit.
        assert_eq!(respell("ثلاثة وعشرة", "ar"), None);
        // The second unit opens a larger number: read whole by the walk.
        assert_eq!(respell("ثلاثة وأربعة عشر", "ar"), None);
        assert_eq!(respell("ثلاثة وأربعة آلاف", "ar"), None);
        assert_eq!(respell("ثلاثة وخمسة ملايين", "ar"), None);
    }

    #[test]
    fn ar_scale_chains_and_unit_pairs_7257() {
        let read =
            |t: &str| crate::w2n_sentence::words2num_sentence(t, "ar", "cardinal", false).unwrap();
        assert_eq!(read("3 ملايين و500 ألف"), "3500000");
        assert_eq!(read("مليون و200 ألف"), "1200000");
        assert_eq!(read("ألف و500"), "1500");
        assert_eq!(read("ثلاثة وأربعة"), "3 و4");
        assert_eq!(read("(خمسة) و«ستة»"), "(5) و«6»");
        assert_eq!(read("ثلاثة وعشرون"), "23");
        // A chain, and the short feminine units.
        assert_eq!(read("خمسة وستة وسبعة"), "5 و6 و7");
        assert_eq!(read("اثنان وثلاثة وأربعة وخمسة"), "2 و3 و4 و5");
        assert_eq!(read("بين ست وسبع ساعات"), "بين 6 و7 ساعات");
        assert_eq!(read("خمس وست"), "5 و6");
        // A word glued to "و" after the units ends the chain; "واحد" opens one.
        assert_eq!(read("ثلاثة وأربعة وذهبت"), "3 و4 وذهبت");
        assert_eq!(read("رقم واحد واثنان"), "رقم 1 و2");
    }

    #[test]
    fn arabic_dual_construct_before_a_noun() {
        assert_eq!(sent("ar", "ألفا دولار"), "2000 دولار");
        assert_eq!(sent("ar", "مليونا شخص"), "2000000 شخص");
        assert_eq!(sent("ar", "مائتا دولار"), "200 دولار");
        // The singular accusative: alone, after a count, before a number word.
        assert_eq!(sent("ar", "ربح ألفا"), "ربح 1000");
        // Before a preposition or a particle: no noun follows.
        assert_eq!(
            sent("ar", "خسر مليونا في البورصة"),
            "خسر 1000000 في البورصة"
        );
        assert_eq!(sent("ar", "ربح ألفا من الدولارات"), "ربح 1000 من الدولارات");
        assert_eq!(sent("ar", "دفع ألفا ثم غادر"), "دفع 1000 ثم غادر");
        assert_eq!(sent("ar", "عشرون ألفا"), "20000");
        assert_eq!(sent("ar", "ألفا وخمسمئة"), "1500");
        // مئتا is also "dead" once folded (ميتا): read before a scale word only.
        assert_eq!(sent("ar", "عثر عليه ميتا"), "عثر عليه ميتا");
        assert_eq!(sent("ar", "مئتا ألف"), "200000");
        assert_eq!(respell("ربح ألفا", "ar"), None);
    }

    #[test]
    fn arabic_short_feminine_units() {
        assert_eq!(sent("ar", "ست سنوات"), "6 سنوات");
        assert_eq!(sent("ar", "خمس دقائق"), "5 دقائق");
        assert_eq!(sent("ar", "سبع ألوان"), "7 ألوان");
        assert_eq!(sent("ar", "ثلاث سنوات"), "3 سنوات");
        assert_eq!(sent("ar", "عندي ست"), "عندي 6");
        assert_eq!(sent("ar", "ست آلاف"), "6000");
        assert_eq!(sent("ar", "خمس عشرة سنة"), "15 سنة");
        // The nouns: before a definite noun, after the vocative, behind a
        // glued prefix ("لست" is "I am not").
        for kept in [
            "ست البيت وست الكل",
            "يا ست الكل",
            "خمس السكان وعشر الدخل",
            "ست الحبايب",
            "لست متأكدا",
            "بخمس دقائق",
            "الخمس",
        ] {
            assert_eq!(sent("ar", kept), kept);
        }
        // An ordinal's second word stays as the walk reads it.
        assert_eq!(sent("ar", "القرن التاسع عشر"), "القرن 19");
    }

    #[test]
    fn arabic_hundred_spellings() {
        assert_eq!(sent("ar", "مئة وخمسة وعشرون"), "125");
        assert_eq!(sent("ar", "تلتمية وخمسين"), "350");
        assert_eq!(sent("ar", "خمسمئة دولار"), "500 دولار");
        // مئة folds to مية, also "water": a number only inside a longer one.
        for kept in ["شربت مية باردة", "مية", "كمية كبيرة", "بمية"] {
            assert_eq!(sent("ar", kept), kept);
        }
        assert_eq!(sent("ar", "خمسون في المئة"), "50 في المئة");
    }

    #[test]
    fn arabic_halves_and_quarters_of_a_scale() {
        for (text, want) in [
            ("مليون ونصف", "1500000"),
            ("ألف ونصف", "1500"),
            ("ثلاثة ملايين ونصف", "3500000"),
            ("مليون ونصف المليون", "1500000"),
            ("مليون ونصف مليون دولار", "1500000 دولار"),
            ("نصف مليون", "500000"),
            ("ربع مليون", "250000"),
            ("حوالي مليار ونصف.", "حوالي 1500000000."),
        ] {
            assert_eq!(sent("ar", text), want, "{text}");
        }
        // A half of a number below a thousand is no whole number.
        assert_eq!(sent("ar", "ثلاثة ونصف"), "3 ونصف");
        // Only before a singular scale word, and not behind a glued prefix.
        assert_eq!(respell("نصف ملايين", "ar"), None);
        assert_eq!(respell("بنصف مليون", "ar"), None);
        assert_eq!(respell("نصف الطريق", "ar"), None);
    }

    #[test]
    fn arabic_figures_after_a_scale() {
        assert_eq!(sent("ar", "ألف و500"), "1500");
        // Not below the scale: two numbers.
        assert_eq!(respell("ألف و1500", "ar"), None);
        // Before a smaller scale word the group joins the number (#7257):
        // 1200000. A larger one ends it.
        assert_eq!(sent("ar", "مليون و200 ألف"), "1200000");
        assert_eq!(sent("ar", "ألف و2 مليون"), "1000 و2 مليون");
    }

    #[test]
    fn romanian_millions_and_a_half() {
        assert_eq!(
            sent("ro", "Au investit două milioane și jumătate de euro."),
            "Au investit 2500000 de euro."
        );
        assert_eq!(sent("ro", "un milion și jumătate"), "1500000");
        // The half of a noun of its own, or of a thousand, is no scale half.
        assert_eq!(respell("două milioane și jumătate oră", "ro"), None);
        assert_eq!(respell("două mii și jumătate", "ro"), None);
    }
}
