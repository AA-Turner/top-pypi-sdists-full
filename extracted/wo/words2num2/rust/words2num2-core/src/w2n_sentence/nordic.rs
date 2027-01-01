//! The Nordic number rules of gladia-normalization's gladia-4 reader (#7257),
//! for da, no and sv.
//!
//! - "og" / "och" joins the groups of one number: da "nitten hundrede fem og
//!   firs" -> 1985, no "tohundre og femti" -> 250, sv "två tusen och tjugo" ->
//!   2020, and the da unit before its tens, "en og tyve" -> 21. A larger scale
//!   after the group keeps it in the number: "tre hundre og femti tusen" ->
//!   350000.
//! - Two groups of the same scale stay two numbers: "fem tusind og seks tusind"
//!   -> "5000 og 6000", "to hundre og tre hundre" -> "200 og 300"; so does a
//!   unit and a number that is not its tens ("fem og seks").
//! - After a thousand, "og" + the unaccented "en" / "et" is the article of what
//!   follows: "tusind og et par" -> "1000 og et par".
//! - The 1st and 2nd that are also everyday words ("for første gang", "de andre
//!   barna") are a rank only next to a month, like en "first" / "second".

use bigdecimal::num_traits::{One, Zero};
use num_bigint::BigInt;

use super::{py_str_isspace, Converter, W2nValue};
use crate::constants::{
    DA_AMBIGUOUS_RANKS, DA_MONTHS, DA_NO_AND, LANG_DA, LANG_DK, LANG_NB, LANG_NN, LANG_NO, LANG_SV,
    NORDIC_ARTICLE_ONES, NORDIC_ARTICLE_SPLIT_SCALE, NORDIC_MIN_SCALE, NORDIC_SCALE_STEP,
    NORDIC_TENS_MAX, NORDIC_TENS_MIN, NORDIC_TENS_STEP, NORDIC_UNIT_MAX, NO_AMBIGUOUS_RANKS,
    NO_MONTHS, SV_AMBIGUOUS_RANKS, SV_AND, SV_MONTHS, TO_CARDINAL, TO_YEAR,
};

fn base(resolved: &str) -> &str {
    resolved.split(&['_', '-'][..]).next().unwrap_or(resolved)
}

/// da says the unit before its tens ("en og tyve"); no and sv do not (gladia-4
/// reads no "fem og tjue" as two numbers).
fn unit_before_tens(resolved: &str) -> bool {
    matches!(base(resolved), LANG_DA | LANG_DK)
}

fn is_da_no(resolved: &str) -> bool {
    matches!(
        base(resolved),
        LANG_DA | LANG_DK | LANG_NO | LANG_NB | LANG_NN
    )
}

/// The word that joins the groups of one number, or `None` outside da/no/sv.
pub(super) fn and_word(resolved: &str) -> Option<&'static str> {
    if is_da_no(resolved) {
        Some(DA_NO_AND)
    } else if base(resolved) == LANG_SV {
        Some(SV_AND)
    } else {
        None
    }
}

/// The run-internal words the walker lets a sv number cross ("hundra och
/// fem"); da/no get "og" from the renderer's connectors.
pub(super) const SV_RUN_WORDS: &[&str] = &[SV_AND];

/// The 1st and 2nd that are also everyday words, as written.
pub(super) fn ambiguous_ranks(resolved: &str) -> Option<&'static [&'static str]> {
    match base(resolved) {
        LANG_DA | LANG_DK => Some(DA_AMBIGUOUS_RANKS),
        LANG_NO | LANG_NB | LANG_NN => Some(NO_AMBIGUOUS_RANKS),
        LANG_SV => Some(SV_AMBIGUOUS_RANKS),
        _ => None,
    }
}

/// Is `word` (normalised) one of those ranks?
pub(super) fn is_ambiguous_rank(ranks: &[&str], word: &str) -> bool {
    ranks.iter().any(|r| crate::normalize(r) == word)
}

/// Is `word` a da/no/sv month name? Only the date reading of those ranks
/// reads it: the shared month list keeps them out, so an article next to a
/// month stays the article ("i maj en dag").
pub(super) fn is_month(resolved: &str, word: Option<&str>) -> bool {
    let names = match base(resolved) {
        LANG_DA | LANG_DK => DA_MONTHS,
        LANG_NO | LANG_NB | LANG_NN => NO_MONTHS,
        LANG_SV => SV_MONTHS,
        _ => return false,
    };
    word.is_some_and(|w| {
        let norm = crate::normalize(w);
        names.split_whitespace().any(|m| m == norm)
    })
}

/// The words of a run, normalised, hyphens read as spaces.
fn words(text: &str) -> Vec<String> {
    crate::normalize(text)
        .replace('-', " ")
        .split_whitespace()
        .map(str::to_string)
        .collect()
}

fn int(converter: &Converter, to: &str, text: &str) -> Option<BigInt> {
    match converter.convert(to, text, false) {
        Ok(W2nValue::Int(v)) => Some(v),
        _ => None,
    }
}

fn in_range(v: &BigInt, lo: i64, hi: i64) -> bool {
    *v >= BigInt::from(lo) && *v <= BigInt::from(hi)
}

fn is_unit(converter: &Converter, word: &str) -> bool {
    int(converter, TO_CARDINAL, word).is_some_and(|v| in_range(&v, 1, NORDIC_UNIT_MAX))
}

fn is_tens(converter: &Converter, word: &str) -> bool {
    int(converter, TO_CARDINAL, word).is_some_and(|v| {
        in_range(&v, NORDIC_TENS_MIN, NORDIC_TENS_MAX)
            && (&v % BigInt::from(NORDIC_TENS_STEP)).is_zero()
    })
}

/// The scale a lone scale word stands for (100, 1000, 10^6, ...), or `None`.
fn scale_value(converter: &Converter, word: &str) -> Option<BigInt> {
    let v = int(converter, TO_CARDINAL, word)?;
    let digits = v.to_string();
    let power = digits.starts_with('1') && digits[1..].bytes().all(|b| b == b'0');
    (power && v >= BigInt::from(NORDIC_MIN_SCALE)).then_some(v)
}

/// The place of the lowest non-zero digit of `v`: 1 for 1905, 100 for 1900,
/// 1000 for 5000. A group after "og" joins only below it.
fn place(v: &BigInt) -> BigInt {
    let ten = BigInt::from(NORDIC_TENS_STEP);
    let mut p = BigInt::one();
    if v.is_zero() {
        return p;
    }
    while (v % (&p * &ten)).is_zero() {
        p *= &ten;
    }
    p
}

/// The scale group a number ends in: 100 for 1900 and 300, 1000 for 5000 and
/// 20000, 10^6 for 3000000; below a hundred, its lowest digit's place.
fn scale_group(v: &BigInt) -> BigInt {
    let p = place(v);
    let hundred = BigInt::from(NORDIC_MIN_SCALE);
    let step = BigInt::from(NORDIC_SCALE_STEP);
    if p < step {
        return if p < hundred { p } else { hundred };
    }
    let mut m = step.clone();
    while &m * &step <= p {
        m *= &step;
    }
    m
}

/// The next scale above `m`: 1000 above the hundred, then by thousands.
fn next_scale(m: &BigInt) -> BigInt {
    let step = BigInt::from(NORDIC_SCALE_STEP);
    if *m < step {
        step
    } else {
        m * step
    }
}

/// Does the group of value `v` after "og" start a number of its own after the
/// number `total`? Below a hundred, when it reaches the place of `total`'s
/// lowest digit ("fem og seks"); after a scale group, when it is of that same
/// scale ("fem tusind og seks tusind", "to hundre og tre hundre"). A smaller
/// group is the rest of the number, a larger scale multiplies it ("tre hundre og
/// femti tusen").
fn starts_own_number(total: &BigInt, v: &BigInt) -> bool {
    let m = scale_group(total);
    if m < BigInt::from(NORDIC_MIN_SCALE) {
        return *v >= m;
    }
    if *v < m {
        return false;
    }
    *v < next_scale(&m) || !larger_scale_joins(total, v)
}

/// A group of a larger scale than `total` ends in (`v`, "halvtreds tusind")
/// multiplies the part of `total` below that scale, when that part is a
/// hundreds group: "tre hundrede og halvtreds tusind" is (300 + 50) x 1000, "en
/// million og to hundrede og halvtreds tusind" 1000000 + 250 x 1000. A part of a
/// thousand or more is a number of its own: "fem tusind og to millioner" is two.
fn larger_scale_joins(total: &BigInt, v: &BigInt) -> bool {
    let low = total % scale_group(v);
    low < BigInt::from(NORDIC_SCALE_STEP)
}

/// da "<unit> og <tens>" ("fem og firs", "en og tyve") written as the
/// renderer's one word for their sum ("femogfirs"); `None` when
/// the words hold no such pair.
fn merge_unit_and_tens(converter: &Converter, and: &str, ws: &[String]) -> Option<Vec<String>> {
    let renderer = num2words2_core::get_lang_by_key(converter.n2w_key())?;
    let mut out: Vec<String> = Vec::with_capacity(ws.len());
    let mut merged = false;
    let mut k = 0;
    while k < ws.len() {
        let pair = k + 2 < ws.len()
            && ws[k + 1] == and
            && is_unit(converter, &ws[k])
            && is_tens(converter, &ws[k + 2]);
        if pair {
            let sum =
                int(converter, TO_CARDINAL, &ws[k])? + int(converter, TO_CARDINAL, &ws[k + 2])?;
            out.push(crate::normalize(&renderer.to_cardinal(&sum).ok()?));
            merged = true;
            k += 3;
        } else {
            out.push(ws[k].clone());
            k += 1;
        }
    }
    merged.then_some(out)
}

/// Does "og" / "och" and a number word follow? Then a scale word the renderer
/// only writes glued ("hundra" in sv "etthundra") opens the run: "hundra och
/// fem" is 105.
pub(super) fn and_group_follows(
    converter: &Converter,
    resolved: &str,
    next: Option<String>,
    next2: Option<String>,
) -> bool {
    let Some(and) = and_word(resolved) else {
        return false;
    };
    next.is_some_and(|w| crate::normalize(&w) == and)
        && next2.is_some_and(|w| int(converter, TO_CARDINAL, &crate::normalize(&w)).is_some())
}

/// da: is `head` a unit, then "og" and a tens word ("en og tyve")? The one
/// that is also the article is then the number.
pub(super) fn unit_and_tens_follow(
    converter: &Converter,
    resolved: &str,
    head: &str,
    next: Option<&str>,
    next2: Option<&str>,
) -> bool {
    unit_before_tens(resolved)
        && next.is_some_and(|w| crate::normalize(w) == DA_NO_AND)
        && is_unit(converter, &crate::normalize(head))
        && next2.is_some_and(|w| is_tens(converter, &crate::normalize(w)))
}

/// The value of a run that holds "og" / "och" between its groups, where the
/// converter reads it as no number: each group reads alone, and a group joins
/// the ones before it only below their lowest digit ("to tusind og tre
/// hundrede" = 2300, "nittenhundre og nitti" = 1990). `None` when it is no
/// such number ("fem og seks", "fem tusind og seks tusind").
pub(super) fn read_and_groups(
    converter: &Converter,
    resolved: &str,
    to: &str,
    text: &str,
) -> Option<W2nValue> {
    let and = and_word(resolved)?;
    if to != TO_CARDINAL && to != TO_YEAR {
        return None;
    }
    let mut ws = words(text);
    if !ws.iter().any(|w| w == and) {
        return None;
    }
    if unit_before_tens(resolved) {
        if let Some(merged) = merge_unit_and_tens(converter, and, &ws) {
            if let Some(v) = int(converter, to, &merged.join(" ")) {
                return Some(W2nValue::Int(v));
            }
            ws = merged;
        }
    }
    let mut groups = ws.split(|w| w == and);
    let first = groups.next()?;
    let mut total = int(converter, to, &first.join(" "))?;
    let mut joined = false;
    for group in groups {
        let v = int(converter, TO_CARDINAL, &group.join(" "))?;
        if v.is_zero() || starts_own_number(&total, &v) {
            return None;
        }
        let m = scale_group(&total);
        // Below a hundred the converter reads its own compounds ("tyve og en");
        // a unit after a bare ten is a second number (sv "tio och fem").
        if m < BigInt::from(NORDIC_MIN_SCALE) {
            return None;
        }
        if v < m {
            total += v;
        } else {
            // "tre hundrede og halvtreds tusind": the larger scale multiplies the
            // hundreds group before it, (300 + 50) x 1000.
            let k = group
                .iter()
                .position(|w| scale_value(converter, w).is_some_and(|s| s > m))?;
            if k == 0 {
                return None;
            }
            let head = int(converter, TO_CARDINAL, &group[..k].join(" "))?;
            let s = scale_value(converter, &group[k])?;
            let tail = &group[k + 1..];
            let t = if tail.is_empty() {
                BigInt::zero()
            } else {
                int(converter, TO_CARDINAL, &tail.join(" "))?
            };
            let low = &total % &s;
            if head >= s || t >= s || low >= BigInt::from(NORDIC_SCALE_STEP) {
                return None;
            }
            total = &total - &low + (low + head) * &s + t;
        }
        joined = true;
    }
    joined.then_some(W2nValue::Int(total))
}

/// Does the last "og" / "och" of the run `run` (as written, `rest` the parts
/// after it) part two numbers rather than join one? Yes when the group after it
/// reaches the place of the group before ("fem og seks", "fem tusind og seks
/// tusind"), counting a scale word that follows the run ("to hundre og tre |
/// hundre"), and when it is the article one after a thousand ("tusind og et
/// par"). A da/no unit before its tens ("en og tyve") is one number.
pub(super) fn and_splits(
    converter: &Converter,
    resolved: &str,
    run: &str,
    rest: &[String],
) -> bool {
    let Some(and) = and_word(resolved) else {
        return false;
    };
    let stripped = super::rstrip_punct(run.trim()).to_string();
    let ws = words(&stripped);
    let Some(at) = ws.iter().rposition(|w| w == and) else {
        return false;
    };
    if at == 0 || at + 1 == ws.len() {
        return false;
    }
    let (left, right) = (&ws[..at], &ws[at + 1..]);
    // "en og tyve", "fem og tyve tusind": the unit's own tens follow.
    if unit_before_tens(resolved)
        && is_tens(converter, &right[0])
        && is_unit(converter, &left[at - 1])
    {
        return false;
    }
    let value = |g: &[String]| {
        let text = g.join(" ");
        int(converter, TO_CARDINAL, &text).or_else(|| {
            match read_and_groups(converter, resolved, TO_CARDINAL, &text) {
                Some(W2nValue::Int(v)) => Some(v),
                _ => None,
            }
        })
    };
    let (Some(lv), Some(rv)) = (value(left), value(right)) else {
        return false;
    };
    // The unaccented one, as written: "én" is the stressed number. It is the
    // article only of a word that follows ("tusind og et par"); at the end of
    // the sentence or before a mark it is the unit ("i to tusind og en." = 2001).
    let raw_last = stripped.to_lowercase();
    let raw_last = raw_last.split_whitespace().last().unwrap_or_default();
    let word_follows = stripped.len() == run.trim().len()
        && rest
            .iter()
            .find(|p| !py_str_isspace(p))
            .is_some_and(|p| !super::rstrip_punct(p).is_empty());
    if right.len() == 1
        && word_follows
        && NORDIC_ARTICLE_ONES.contains(&raw_last)
        && scale_value(converter, &left[at - 1])
            .is_some_and(|s| s >= BigInt::from(NORDIC_ARTICLE_SPLIT_SCALE))
    {
        return true;
    }
    // A scale word after the run multiplies the group ("to hundre og tre |
    // hundre"), unless a mark ends the number first ("tre, hundre").
    let marked = super::rstrip_punct(run.trim_end()).len() != run.trim_end().len();
    let next = rest
        .iter()
        .find(|p| !py_str_isspace(p))
        .map(|p| super::rstrip_punct(p).to_string());
    let follows = next
        .filter(|_| !marked)
        .and_then(|w| scale_value(converter, &crate::normalize(&w)));
    let full = match follows {
        Some(s) => &rv * s,
        None => rv,
    };
    starts_own_number(&lv, &full)
}

#[cfg(test)]
#[path = "nordic_tests.rs"]
mod tests;
