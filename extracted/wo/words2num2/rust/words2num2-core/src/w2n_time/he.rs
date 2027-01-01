//! Hebrew clock times (#5709), after "בשעה" (at the hour) or "השעה" (the time is):
//!
//! | spoken | written |
//! |---|---|
//! | בשעה חמש וחצי | בשעה 5:30 |
//! | בשעה חמש ורבע | בשעה 5:15 |
//! | בשעה חמש ועשרים [דקות] | בשעה 5:20 |
//! | בשעה רבע לשש | בשעה 5:45 |
//!
//! Without the marker it is no time: "שעה וחצי" (an hour and a half), "חמש וחצי
//! קילו". An hour alone ("בשעה חמש") is left to the walk.

use super::{clock, number, word, Span, Tok};

pub(super) const LANG: &str = crate::constants::LANG_HE;
pub(super) const KEYS: &[&str] = &["שעה"];
const MARKERS: &[&str] = &["בשעה", "השעה", "לשעה"];
const AND_HALF: &str = "וחצי";
const AND_QUARTER: &str = "ורבע";
const QUARTER: &str = "רבע";
/// "רבע לשש": the ל of "to" glued to the hour.
const TO_PREFIX: char = 'ל';
/// The conjunction glued to the minutes: "ועשרים".
const AND_PREFIX: char = 'ו';
const MINUTE_WORDS: &[&str] = &["דקות", "דקה"];
/// The parts of the day after a time ("בשעה שמונה ועשרים בערב"): they end the
/// minutes as the minute word does, and stay after the time.
const DAY_PARTS: &[&str] = &["בבוקר", "בערב", "בלילה", "בצהריים", "בצהרים", "אחה\"צ"];
const TEN: i64 = 10;
/// 20, whose hours 21..=23 are spoken as two words.
const TWENTY: i64 = 20;
/// The ten of the two-word hours 11 and 12, and of the minutes 11..19.
const TEN_WORDS: &[&str] = &["עשרה", "עשר"];
const QUARTER_MINUTES: i64 = 15;
const HALF_HOUR: i64 = 30;
const LAST_MINUTE: i64 = 59;
const LAST_HOUR: i64 = 24;
const HOURS_ON_DIAL: i64 = 12;

/// The hour of one or two words at `k` (11 and 12 are "אחת עשרה", "שתים עשרה"):
/// its value and how many words it takes. `first` is the first word, its "ל"
/// already cut in "רבע לשתים עשרה".
fn hour_at(toks: &[Tok], k: usize, first: &str, max: i64) -> Option<(i64, usize)> {
    match word(toks, k + 1) {
        Some(ten) if TEN_WORDS.contains(&ten) => {
            if !toks[k].trail.is_empty() {
                return None;
            }
            let h = number(LANG, &[first, ten]).filter(|h| (1..=max).contains(h))?;
            Some((h, 2))
        }
        // 21..=24 are two words, the unit glued to its ו ("עשרים ושלוש"); read
        // as one hour unless a minute word follows ("עשרים ושלוש דקות" is 20:03).
        Some(unit) if number(LANG, &[first]) == Some(TWENTY) && toks[k].trail.is_empty() => {
            let u = unit
                .strip_prefix(AND_PREFIX)
                .and_then(|u| number(LANG, &[u]));
            let minutes_follow = word(toks, k + 2).is_some_and(|w| MINUTE_WORDS.contains(&w));
            match u
                .map(|u| TWENTY + u)
                .filter(|h| (TWENTY + 1..=max).contains(h))
            {
                Some(h) if !minutes_follow => Some((h, 2)),
                // 20 alone, within the dial ("רבע לעשרים" is no 7:45).
                _ => (TWENTY <= max).then_some((TWENTY, 1)),
            }
        }
        _ => number(LANG, &[first])
            .filter(|h| (0..=max).contains(h))
            .map(|h| (h, 1)),
    }
}

pub(super) fn span(toks: &[Tok], i: usize) -> Option<Span> {
    let marker = word(toks, i)?;
    if !MARKERS.contains(&marker) || !toks[i].trail.is_empty() {
        return None;
    }
    let lead = format!("{marker} ");
    // "בשעה רבע לשש": a quarter to six.
    if word(toks, i + 1) == Some(QUARTER) && toks[i + 1].trail.is_empty() {
        let first = word(toks, i + 2)?.strip_prefix(TO_PREFIX)?;
        let (h, n) = hour_at(toks, i + 2, first, HOURS_ON_DIAL)?;
        if h == 0 {
            return None;
        }
        let (h, mm) = clock(h, -QUARTER_MINUTES, HOURS_ON_DIAL);
        let h = if h == 0 { HOURS_ON_DIAL } else { h };
        return Some(Span {
            len: 2 + n,
            text: format!("{lead}{h}:{mm:02}"),
        });
    }
    let (h, n) = hour_at(toks, i + 1, word(toks, i + 1)?, LAST_HOUR)?;
    // The word after the hour.
    let k = i + 1 + n;
    if !toks[k - 1].trail.is_empty() {
        return None;
    }
    let next = word(toks, k)?;
    let (mm, extra) = match next {
        AND_HALF => (HALF_HOUR, 1),
        AND_QUARTER => (QUARTER_MINUTES, 1),
        _ => {
            let first = next.strip_prefix(AND_PREFIX)?;
            // 11..19 are the unit, then the ten ("וחמש עשרה" is 15, "ושתים עשרה"
            // 12), never the unit alone (8:05).
            let teen = toks[k]
                .trail
                .is_empty()
                .then(|| {
                    let ten = word(toks, k + 1).filter(|t| TEN_WORDS.contains(t))?;
                    number(LANG, &[first, ten])
                })
                .flatten()
                .filter(|m| (TEN + 1..TWENTY).contains(m));
            let (m, words) = match teen {
                Some(t) => (t, 2),
                None => {
                    let m = number(LANG, &[first]).filter(|m| (1..=LAST_MINUTE).contains(m))?;
                    // 21..59 are the tens, then "ו" + the unit ("ועשרים וחמש" is 25).
                    let unit_word = (m % TEN == 0 && m >= TWENTY && toks[k].trail.is_empty())
                        .then(|| {
                            word(toks, k + 1)?
                                .strip_prefix(AND_PREFIX)
                                .and_then(|u| number(LANG, &[u]))
                        })
                        .flatten()
                        .filter(|u| (1..TEN).contains(u));
                    match unit_word {
                        Some(u) => (m + u, 2),
                        None => (m, 1),
                    }
                }
            };
            let after = k + words;
            let unit = toks[after - 1].trail.is_empty()
                && word(toks, after).is_some_and(|w| MINUTE_WORDS.contains(&w));
            // "בשעה שמונה ועשרים אנשים הגיעו": without a minute word, the minutes
            // end the clause; a word after them is the count's noun.
            if !unit
                && toks[after - 1].trail.is_empty()
                && word(toks, after).is_some_and(|w| !DAY_PARTS.contains(&w))
            {
                return None;
            }
            (m, if unit { words + 1 } else { words })
        }
    };
    Some(Span {
        len: 1 + n + extra,
        text: format!("{lead}{h}:{mm:02}"),
    })
}
