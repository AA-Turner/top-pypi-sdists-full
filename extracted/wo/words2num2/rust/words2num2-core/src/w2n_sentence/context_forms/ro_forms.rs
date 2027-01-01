//! ro number forms read with the words around them, as gladia-normalization's
//! gladia-4 reader reads them (#7257):
//!
//! - an ordinal after its article, "al" or "a", also behind "de-": "al
//!   treilea" = "al 3-lea", "a doua zi" = "a 2-a zi", "cel de-al doilea" =
//!   "cel de-al 2-lea", "al douăzeci și unulea" = "al 21-lea";
//! - "întâi" before a month is the day: "pe întâi decembrie" = "pe 1
//!   decembrie";
//! - the tens and the unit said as one word: "douăzecișicinci" = 25, and the
//!   fused fives "patrușcinci" = 45;
//! - two numbers joined by a hyphen are a range: "două-trei zile" = "2-3
//!   zile".
//!
//! The ordinals, the day and the range are written in figures here, which the
//! walk leaves as they are; a glued number is respelled into the words the
//! walk reads.

use super::{n, render, tight, Edit, Word};
use crate::constants::{
    RO_AND_WORD, RO_CARDINAL_FEMININE_END, RO_DEFINITE_ENDINGS, RO_FIRST_DAY_FIGURE,
    RO_FIRST_DAY_WORD, RO_FUSED_FIVE_TAIL, RO_FUSED_FIVE_WORD, RO_HUNDRED, RO_MONTHS, RO_MONTH_MAY,
    RO_OPT_VERB, RO_OPT_VERB_OBJECT, RO_ORDINAL_ARTICLE_DE, RO_ORDINAL_ARTICLE_FEMININE,
    RO_ORDINAL_ARTICLE_MASCULINE, RO_ORDINAL_ENDING_FEMININE, RO_ORDINAL_ENDING_MASCULINE,
    RO_ORDINAL_MAX_WORDS, RO_ORDINAL_SENTENCE_OPENERS, RO_ORDINAL_SUFFIX_FEMININE,
    RO_ORDINAL_SUFFIX_MASCULINE, RO_RANGE_HYPHEN, RO_SENTENCE_MARKS, RO_TENS, TO_CARDINAL,
    TO_ORDINAL,
};
use crate::w2n_lang_en::W2nValue;

/// The whole value of `text` read as `to`, when it fits an `i64`.
fn int_value(lang: &str, text: &str, to: &str) -> Option<i64> {
    if text.is_empty() || text.chars().any(|c| c.is_ascii_digit()) {
        return None;
    }
    match super::super::words2num(text, lang, to).ok()? {
        W2nValue::Int(v) => i64::try_from(v).ok(),
        _ => None,
    }
}

/// "al treilea" -> "al 3-lea", "a doua" -> "a 2-a": the ordinal after the
/// article `ws[i]`, written in figures with Romanian's ending. The longest
/// span that reads as an ordinal wins ("a douăzeci și una" is 21, not "a
/// douăzeci"). Returns the words consumed from the article.
pub(super) fn ordinal_after_article(
    lang: &str,
    ws: &[Word],
    i: usize,
    edits: &mut Vec<Edit>,
) -> Option<usize> {
    let norm = ws[i].norm();
    let article = norm.strip_prefix(RO_ORDINAL_ARTICLE_DE).unwrap_or(norm);
    let (ending, suffix) = if article == n(RO_ORDINAL_ARTICLE_MASCULINE) {
        (RO_ORDINAL_ENDING_MASCULINE, RO_ORDINAL_SUFFIX_MASCULINE)
    } else if article == n(RO_ORDINAL_ARTICLE_FEMININE) {
        (RO_ORDINAL_ENDING_FEMININE, RO_ORDINAL_SUFFIX_FEMININE)
    } else {
        return None;
    };
    // "Carol al doilea": a regnal name keeps its ordinal in words.
    if i > 0 && after_a_name(ws, i - 1) {
        return None;
    }
    // Only a number word follows an ordinal's article: one cheap read rejects
    // "a casa", "a fost" before the span's parses.
    let next = ws.get(i + 1).filter(|_| tight(ws, i))?;
    if int_value(lang, next.core, TO_CARDINAL).is_none()
        && int_value(lang, &format!("{article} {}", next.core), TO_ORDINAL).is_none()
    {
        return None;
    }
    // The words after the article, nothing but a space between them.
    let mut last = i;
    while last + 1 < ws.len() && last - i < RO_ORDINAL_MAX_WORDS && tight(ws, last) {
        last += 1;
    }
    for end in (i + 1..=last).rev() {
        if !ws[end].norm().ends_with(ending) {
            continue;
        }
        // "a două accidente": the genitive article before a cardinal.
        if ws[end]
            .core
            .to_lowercase()
            .ends_with(RO_CARDINAL_FEMININE_END)
        {
            continue;
        }
        // "a opta pentru": the infinitive "to opt for".
        if end == i + 1
            && ws[end].norm() == n(RO_OPT_VERB)
            && ws
                .get(end + 1)
                .is_some_and(|w| w.norm() == n(RO_OPT_VERB_OBJECT))
        {
            return None;
        }
        let words: Vec<&str> = ws[i + 1..=end].iter().map(|w| w.core).collect();
        let phrase = format!("{article} {}", words.join(" "));
        // The 1st is "primul" / "prima", never after the article.
        let Some(v) = int_value(lang, &phrase, TO_ORDINAL).filter(|&v| v > 1) else {
            continue;
        };
        let (first, tail) = (&ws[i + 1], &ws[end]);
        edits.push((
            first.start,
            tail.end,
            format!("{}{v}{suffix}{}", first.lead, tail.trail),
        ));
        return Some(end + 1 - i);
    }
    None
}

/// The word `ws[j]` before an article names a person: capitalised, nothing
/// after it, not a sentence's opening verb; a sentence's first word also does
/// not end as a noun with its article ("Capitolul al doilea" is read).
fn after_a_name(ws: &[Word], j: usize) -> bool {
    let w = &ws[j];
    if !w.core.chars().next().is_some_and(char::is_uppercase)
        || !w.trail.is_empty()
        || RO_ORDINAL_SENTENCE_OPENERS
            .split_whitespace()
            .any(|o| o == w.norm())
    {
        return false;
    }
    let opens = j == 0
        || ws[j - 1]
            .trail
            .trim_end()
            .ends_with(|c: char| RO_SENTENCE_MARKS.contains(c));
    !opens
        || !RO_DEFINITE_ENDINGS
            .split_whitespace()
            .any(|e| w.norm().ends_with(e))
}

/// "întâi decembrie" -> "1 decembrie": the first of a month.
pub(super) fn first_before_month(ws: &[Word], i: usize, edits: &mut Vec<Edit>) -> Option<usize> {
    let w = &ws[i];
    if w.norm() != n(RO_FIRST_DAY_WORD) || !tight(ws, i) {
        return None;
    }
    let month = ws[i + 1].norm();
    if !RO_MONTHS.split_whitespace().any(|m| m == month) {
        return None;
    }
    // "Întâi mai verificăm": the adverb, unless the clause ends or a figure follows.
    if month == n(RO_MONTH_MAY) {
        let ends = !ws[i + 1].trail.is_empty() || i + 2 >= ws.len();
        let figure = ws
            .get(i + 2)
            .is_some_and(|w| w.core.starts_with(|c: char| c.is_ascii_digit()));
        if !(ends || figure) {
            return None;
        }
    }
    edits.push((
        w.start,
        w.end,
        format!("{}{RO_FIRST_DAY_FIGURE}{}", w.lead, w.trail),
    ));
    Some(1)
}

/// "douăzecișicinci" -> "douăzeci și cinci", "patrușcinci" -> "patruzeci și
/// cinci": the tens and the unit said as one word, respelled as the renderer
/// writes their sum.
pub(super) fn glued_tens(
    lang: &str,
    ws: &[Word],
    i: usize,
    edits: &mut Vec<Edit>,
) -> Option<usize> {
    let w = &ws[i];
    let norm = w.norm();
    if norm.contains(' ') {
        return None;
    }
    let value = fused_five(lang, norm).or_else(|| tens_and_unit(lang, norm))?;
    // A word the reader already reads whole is left to it.
    if int_value(lang, w.core, TO_CARDINAL).is_some() {
        return None;
    }
    edits.push((
        w.start,
        w.end,
        format!("{}{}{}", w.lead, render(lang, value)?, w.trail),
    ));
    Some(1)
}

/// "patrușcinci" = 45: the unit of the tens, "ș", then "cinci".
fn fused_five(lang: &str, norm: &str) -> Option<i64> {
    let unit = int_value(lang, norm.strip_suffix(n(RO_FUSED_FIVE_TAIL))?, TO_CARDINAL)?;
    let five = int_value(lang, RO_FUSED_FIVE_WORD, TO_CARDINAL)?;
    (unit > 1 && unit < RO_TENS).then_some(unit * RO_TENS + five)
}

/// "douăzecișicinci" = 25: a tens, "și", a unit, glued.
fn tens_and_unit(lang: &str, norm: &str) -> Option<i64> {
    let and = n(RO_AND_WORD);
    norm.match_indices(and).find_map(|(at, _)| {
        let tens = int_value(lang, &norm[..at], TO_CARDINAL)?;
        let unit = int_value(lang, &norm[at + and.len()..], TO_CARDINAL)?;
        let is_tens = tens > RO_TENS && tens < RO_HUNDRED && tens % RO_TENS == 0;
        (is_tens && unit > 0 && unit < RO_TENS).then_some(tens + unit)
    })
}

/// "două-trei zile" -> "2-3 zile": two numbers, the second above the first,
/// joined by a hyphen.
pub(super) fn hyphen_range(
    lang: &str,
    ws: &[Word],
    i: usize,
    edits: &mut Vec<Edit>,
) -> Option<usize> {
    let w = &ws[i];
    let (low, high) = w.core.split_once(RO_RANGE_HYPHEN)?;
    if high.contains(RO_RANGE_HYPHEN) {
        return None;
    }
    let low_v = int_value(lang, low, TO_CARDINAL)?;
    let high_v = int_value(lang, high, TO_CARDINAL)?;
    if low_v >= high_v {
        return None;
    }
    // "cinci-șase sute": the range counts a scale, left to the walk.
    if ws
        .get(i + 1)
        .filter(|_| tight(ws, i))
        .and_then(|next| int_value(lang, next.core, TO_CARDINAL))
        .is_some_and(|v| v >= RO_HUNDRED)
    {
        return None;
    }
    edits.push((
        w.start,
        w.end,
        format!("{}{low_v}{RO_RANGE_HYPHEN}{high_v}{}", w.lead, w.trail),
    ));
    Some(1)
}

#[cfg(test)]
mod tests {
    use super::super::respell;
    use crate::constants::{LANG_RO, TO_CARDINAL};

    fn sent(text: &str) -> String {
        super::super::super::words2num_sentence(text, LANG_RO, TO_CARDINAL, false).unwrap()
    }

    #[test]
    fn ordinal_after_its_article() {
        for (text, want) in [
            ("E al treilea din clasă.", "E al 3-lea din clasă."),
            ("A doua zi am plecat.", "A 2-a zi am plecat."),
            ("E în clasa a opta.", "E în clasa a 8-a."),
            ("E al douăzecilea pe listă.", "E al 20-lea pe listă."),
            ("cel de-al doilea", "cel de-al 2-lea"),
            ("cea de-a doua zi", "cea de-a 2-a zi"),
            ("al douăzeci și unulea", "al 21-lea"),
        ] {
            assert_eq!(sent(text), want, "{text}");
        }
        // The infinitive "a opta pentru", and an article before no ordinal.
        assert_eq!(respell("a opta pentru tren", LANG_RO), None);
        assert_eq!(respell("al meu", LANG_RO), None);
        // A regnal name keeps it; a sentence's opening noun and a name ending
        // the sentence before do not.
        assert_eq!(sent("Carol al doilea"), "Carol al doilea");
        assert_eq!(sent("Capitolul al doilea."), "Capitolul al 2-lea.");
        assert_eq!(sent("Partea a doua începe."), "Partea a 2-a începe.");
        assert_eq!(
            sent("Am fost la Ion. A doua zi am plecat."),
            "Am fost la Ion. A 2-a zi am plecat."
        );
        // The genitive article before a cardinal is no ordinal.
        assert_eq!(sent("în urma a două accidente"), "în urma a 2 accidente");
    }

    #[test]
    fn first_of_a_month() {
        assert_eq!(
            sent("Ne vedem pe întâi decembrie."),
            "Ne vedem pe 1 decembrie."
        );
        assert_eq!(respell("mai întâi", LANG_RO), None);
        // "Întâi mai": the adverb mid-clause, May before a figure.
        assert_eq!(sent("Întâi mai verificăm."), "Întâi mai verificăm.");
        assert_eq!(sent("întâi mai 2025"), "1 mai 2025");
    }

    #[test]
    fn glued_tens_and_unit() {
        assert_eq!(
            sent("Mai am douăzecișicinci la sută baterie."),
            "Mai am 25 la sută baterie."
        );
        assert_eq!(sent("Costă patrușcinci de lei."), "Costă 45 de lei.");
        // A tens read whole is the walk's; a unit is no tens.
        assert_eq!(sent("douăzeci de lei"), "20 de lei");
        assert_eq!(respell("treișicinci", LANG_RO), None);
    }

    #[test]
    fn hyphen_range() {
        assert_eq!(sent("două-trei zile"), "2-3 zile");
        assert_eq!(respell("trei-două", LANG_RO), None);
        assert_eq!(respell("unu-doi-trei", LANG_RO), None);
        // A range before a scale is not written as small figures.
        assert!(!sent("cinci-șase sute de oameni").starts_with("5-6"));
    }
}
