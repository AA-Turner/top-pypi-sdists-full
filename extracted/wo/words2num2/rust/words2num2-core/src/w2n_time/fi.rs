//! Finnish clock times (#5709):
//!
//! | spoken | written |
//! |---|---|
//! | kello viisi kolmekymmentä | kello 5:30 |
//! | puoli kolme | 2:30 |
//! | varttia yli kolme / varttia vaille kolme | 3:15 / 2:45 |
//! | viittä yli kolme / kymmentä vaille kolme | 3:05 / 2:50 |
//!
//! "puoli" is also "half" ("puoli kiloa", "puoli tuntia"): the hour after it must be
//! 1..12 and no counted noun may follow it. "kello viisi" alone is left to the walk.

use super::{clock, counted, cuts_number, number_at, word, Span, Tok};

pub(super) const LANG: &str = crate::constants::LANG_FI;
pub(super) const KEYS: &[&str] = &["kello", "klo", "puoli", "yli", "vaille"];
const CLOCK_WORDS: &[&str] = &["kello", "klo"];
const HALF: &str = "puoli";
const PAST: &str = "yli";
const TO: &str = "vaille";
/// The minutes said in the partitive before "yli" / "vaille".
const PARTITIVE_MINUTES: &[(&str, i64)] = &[
    ("viittä", 5),
    ("kymmentä", 10),
    ("varttia", 15),
    ("kahtakymmentä", 20),
    ("kahtakymmentäviittä", 25),
];
const HALF_HOUR: i64 = 30;
const LAST_HOUR: i64 = 23;
const LAST_MINUTE: i64 = 59;
const HOURS_ON_DIAL: i64 = 12;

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

pub(super) fn span(toks: &[Tok], i: usize) -> Option<Span> {
    let w = word(toks, i)?;
    if CLOCK_WORDS.contains(&w) {
        let cue = format!("{w}{}", toks[i].trail);
        if let Some(inner) = relative(toks, i + 1) {
            return Some(Span {
                len: 1 + inner.len,
                text: format!("{cue} {}", inner.text),
            });
        }
        if !toks[i].trail.is_empty() && toks[i].trail != "." {
            return None;
        }
        let k = i + 1;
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

fn relative(toks: &[Tok], i: usize) -> Option<Span> {
    let w = word(toks, i)?;
    if !toks[i].trail.is_empty() {
        return None;
    }
    if w == HALF {
        let (h, n) = dial_hour(toks, i + 1)?;
        return Some(Span {
            len: 1 + n,
            text: written(h, -HALF_HOUR),
        });
    }
    let &(_, m) = PARTITIVE_MINUTES.iter().find(|(p, _)| *p == w)?;
    let sign = match word(toks, i + 1) {
        Some(PAST) => 1,
        Some(TO) => -1,
        _ => return None,
    };
    if !toks[i + 1].trail.is_empty() {
        return None;
    }
    let (h, n) = dial_hour(toks, i + 2)?;
    Some(Span {
        len: 2 + n,
        text: written(h, sign * m),
    })
}
