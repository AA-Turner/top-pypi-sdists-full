//! Hindi clock times (#5709), marked by "बजे" / "बजकर" (o'clock):
//!
//! | spoken | written |
//! |---|---|
//! | साढ़े पाँच बजे / सवा पाँच बजे / पौने छह बजे | 5:30 बजे / 5:15 बजे / 5:45 बजे |
//! | डेढ़ बजे / ढाई बजे | 1:30 बजे / 2:30 बजे |
//! | पाँच बजकर तीस मिनट | 5:30 |
//!
//! Without the marker these are quantities: "साढ़े पाँच किलो" (5.5 kg), "डेढ़ घंटा".
//! An hour alone ("पाँच बजे") is left to the walk; "बजे" stays after the time, as
//! de keeps "Uhr".

use super::{clock, number, word, Span, Tok};

pub(super) const LANG: &str = crate::constants::LANG_HI;
pub(super) const KEYS: &[&str] = &["बज"];
const OCLOCK: &str = "बजे";
const OCLOCK_AND: &str = "बजकर";
const MINUTE_WORDS: &[&str] = &["मिनट", "मिनिट"];
/// साढ़े (+30), सवा (+15), पौने (-15) before an hour.
const RELATIVE: &[(&str, i64)] = &[("साढ़े", 30), ("सवा", 15), ("पौने", -15)];
/// डेढ़ (1:30) and ढाई (2:30) name the whole time.
const WHOLE: &[(&str, i64, i64)] = &[("डेढ़", 1, 30), ("ढाई", 2, 30)];
const LAST_MINUTE: i64 = 59;
const LAST_HOUR: i64 = 24;
const HOURS_ON_DIAL: i64 = 12;

pub(super) fn span(toks: &[Tok], i: usize) -> Option<Span> {
    let w = word(toks, i)?;
    if let Some(&(_, h, mm)) = WHOLE.iter().find(|(x, _, _)| *x == w) {
        return (toks[i].trail.is_empty() && word(toks, i + 1) == Some(OCLOCK)).then(|| Span {
            len: 2,
            text: format!("{h}:{mm:02} {OCLOCK}"),
        });
    }
    if let Some(&(_, add)) = RELATIVE.iter().find(|(x, _)| *x == w) {
        if !toks[i].trail.is_empty() || !toks[i + 1..].first().is_some_and(|t| t.trail.is_empty()) {
            return None;
        }
        let h = number(LANG, &[word(toks, i + 1)?]).filter(|h| (1..=HOURS_ON_DIAL).contains(h))?;
        if word(toks, i + 2) != Some(OCLOCK) {
            return None;
        }
        let (h, mm) = clock(h, add, HOURS_ON_DIAL);
        let h = if h == 0 { HOURS_ON_DIAL } else { h };
        return Some(Span {
            len: 3,
            text: format!("{h}:{mm:02} {OCLOCK}"),
        });
    }
    // "पाँच बजकर तीस मिनट": the hour, "बजकर", the minutes and "मिनट".
    // The cheap test first: only the word before "बजकर" can be the hour.
    if !toks[i].trail.is_empty()
        || word(toks, i + 1) != Some(OCLOCK_AND)
        || !toks[i + 1].trail.is_empty()
    {
        return None;
    }
    let h = number(LANG, &[w]).filter(|h| (0..=LAST_HOUR).contains(h))?;
    let mm = number(LANG, &[word(toks, i + 2)?]).filter(|m| (1..=LAST_MINUTE).contains(m))?;
    let unit = toks[i + 2].trail.is_empty()
        && word(toks, i + 3).is_some_and(|w| MINUTE_WORDS.contains(&w));
    Some(Span {
        len: if unit { 4 } else { 3 },
        text: format!("{h}:{mm:02}"),
    })
}
