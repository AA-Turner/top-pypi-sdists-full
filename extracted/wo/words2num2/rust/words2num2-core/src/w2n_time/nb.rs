//! Norwegian (no, nb) clock times (#5709):
//!
//! | spoken | written |
//! |---|---|
//! | klokka fjorten tretti | klokka 14:30 |
//! | halv tre | 2:30 |
//! | kvart over tre / kvart på tre | 3:15 / 2:45 |
//! | ti over tre / fem på tre | 3:10 / 2:55 |
//! | fem på halv tre / fem over halv tre | 2:25 / 2:35 |
//!
//! "halv", "over" and "på" are everyday words: the hour after them must be 1..12 and
//! no counted noun may follow it ("halv pris", "fem over tre meter").

use super::{clock, counted, cuts_number, number_at, word, Span, Tok};

pub(super) const LANG: &str = crate::constants::LANG_NB;
pub(super) const KEYS: &[&str] = &["klokk", "kl", "halv", "kvart", "over", "på"];
const CLOCK_WORDS: &[&str] = &["klokka", "klokken", "kl"];
const HALF: &str = "halv";
const QUARTER: &str = "kvart";
const PAST: &str = "over";
const TO: &str = "på";
const QUARTER_MINUTES: i64 = 15;
const HALF_HOUR: i64 = 30;
/// "fem over tre": the minutes before "over" / "på" stay under the half hour.
const LAST_RELATIVE_MINUTE: i64 = 29;
const MINUTE_STEP: i64 = 5;
/// The longest minutes spoken before "over" / "på" ("tjuefem" is one word, "tjue
/// fem" two; `number_at` reads up to three).
const MAX_MINUTE_WORDS: usize = 3;
const LAST_HOUR: i64 = 23;
const LAST_MINUTE: i64 = 59;
const HOURS_ON_DIAL: i64 = 12;

/// The hour 1..=12 at `k`, when it is not followed by a counted noun: (hour, words).
fn dial_hour(toks: &[Tok], k: usize) -> Option<(i64, usize)> {
    let (h, n) = number_at(LANG, toks, k, 1..=HOURS_ON_DIAL)?;
    let counts =
        toks[k + n - 1].trail.is_empty() && toks.get(k + n).is_some_and(|t| counted(LANG, t));
    (!counts).then_some((h, n))
}

fn written(h: i64, add: i64) -> String {
    let (h, mm) = clock(h, add, HOURS_ON_DIAL);
    let h = if h == 0 { HOURS_ON_DIAL } else { h };
    format!("{h}:{mm:02}")
}

/// "halv tre" (2:30) at `k`, the words it takes and the minutes from the hour.
fn half(toks: &[Tok], k: usize) -> Option<(i64, usize)> {
    if word(toks, k) != Some(HALF) || !toks[k].trail.is_empty() {
        return None;
    }
    let (h, n) = dial_hour(toks, k + 1)?;
    Some((h * 60 - HALF_HOUR, 1 + n))
}

pub(super) fn span(toks: &[Tok], i: usize) -> Option<Span> {
    let w = word(toks, i)?;
    // "klokka fjorten tretti": the clock word, the hour and its minutes.
    if CLOCK_WORDS.contains(&w) {
        let cue = format!("{w}{}", toks[i].trail);
        let k = i + 1;
        if let Some(inner) = relative(toks, k) {
            return Some(Span {
                len: 1 + inner.len,
                text: format!("{cue} {}", inner.text),
            });
        }
        if !toks[i].trail.is_empty() && toks[i].trail != "." {
            return None;
        }
        let (h, n) = number_at(LANG, toks, k, 0..=LAST_HOUR)?;
        if !toks[k + n - 1].trail.is_empty() {
            return None;
        }
        let (mm, m) = number_at(LANG, toks, k + n, 1..=LAST_MINUTE)?;
        if cuts_number(LANG, toks, k, k + n + m) {
            return None;
        }
        return Some(Span {
            len: 1 + n + m,
            text: format!("{cue} {h}:{mm:02}"),
        });
    }
    relative(toks, i)
}

/// The times said relative to an hour: "halv tre", "kvart over tre", "fem på halv tre".
fn relative(toks: &[Tok], i: usize) -> Option<Span> {
    if let Some((minutes, n)) = half(toks, i) {
        return Some(Span {
            len: n,
            text: written(minutes / 60, minutes % 60),
        });
    }
    // The cheap test first: a direction word within the next words, before any
    // number is parsed (most tokens of a sentence are no time).
    if !(1..=MAX_MINUTE_WORDS).any(|d| matches!(word(toks, i + d), Some(PAST | TO))) {
        return None;
    }
    let (m, n) = if word(toks, i) == Some(QUARTER) {
        (QUARTER_MINUTES, 1)
    } else {
        // Spoken this way the minutes are five, ten, twenty, twenty-five: "tre over
        // to" is more likely a score than 2:03.
        number_at(LANG, toks, i, 1..=LAST_RELATIVE_MINUTE).filter(|&(m, _)| m % MINUTE_STEP == 0)?
    };
    let dir = i + n;
    let sign = match word(toks, dir) {
        Some(PAST) => 1,
        Some(TO) => -1,
        _ => return None,
    };
    if !toks[dir - 1].trail.is_empty() || !toks[dir].trail.is_empty() {
        return None;
    }
    // "fem på halv tre": minutes around the half hour.
    if let Some((minutes, h_len)) = half(toks, dir + 1) {
        let total = minutes + sign * m;
        return Some(Span {
            len: n + 1 + h_len,
            text: written(total / 60, total % 60),
        });
    }
    let (h, h_len) = dial_hour(toks, dir + 1)?;
    if cuts_number(LANG, toks, i, dir + 1 + h_len) {
        return None;
    }
    Some(Span {
        len: n + 1 + h_len,
        text: written(h, sign * m),
    })
}
