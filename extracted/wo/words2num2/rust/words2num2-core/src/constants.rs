//! Language codes and conversion modes the sentence walker and the clock-time
//! pass compare against (#5709): one definition each, so a module never retypes
//! one.

pub const LANG_AF: &str = "af";
pub const LANG_AR: &str = "ar";
pub const LANG_CA: &str = "ca";
pub const LANG_CS: &str = "cs";
pub const LANG_DA: &str = "da";
pub const LANG_DE: &str = "de";
/// Danish, under the country code some callers pass.
pub const LANG_DK: &str = "dk";
pub const LANG_EN: &str = "en";
pub const LANG_ES: &str = "es";
pub const LANG_GL: &str = "gl";
pub const LANG_FI: &str = "fi";
pub const LANG_FR: &str = "fr";
pub const LANG_HE: &str = "he";
pub const LANG_HAW: &str = "haw";
pub const LANG_HI: &str = "hi";
pub const LANG_HU: &str = "hu";
pub const LANG_IT: &str = "it";
/// Norwegian Bokmål.
pub const LANG_NB: &str = "nb";
/// The Norwegian macrolanguage, read as Bokmål.
pub const LANG_NO: &str = "no";
pub const LANG_NL: &str = "nl";
/// Norwegian Nynorsk.
pub const LANG_NN: &str = "nn";
pub const LANG_PL: &str = "pl";
pub const LANG_PT: &str = "pt";
pub const LANG_PT_BR: &str = "pt_BR";
pub const LANG_RO: &str = "ro";
pub const LANG_RU: &str = "ru";
pub const LANG_SK: &str = "sk";
pub const LANG_SV: &str = "sv";
pub const LANG_TR: &str = "tr";
pub const LANG_VI: &str = "vi";

/// The word for one that is never the article: en "one" (the article is "a"),
/// af "een" (the article is "'n") (#7064).
pub const EN_ONE: &str = "one";
pub const AF_ONE: &str = "een";

/// The words for one that `article_words` lists but that are never the
/// article in front of a number: es/gl/ca/it "uno" is the pronoun or the
/// number itself ("llame al uno ocho"); the article is "un"/"una" (#12460).
/// Normalised.
pub const NEVER_ARTICLE_BEFORE_NUMBER: &[&str] = &["uno"];

/// en "oh", the zero of a dictated digit string ("five five five oh one").
pub const EN_DIGIT_OH: &str = "oh";
/// en "o", "oh" as some transcripts spell it ("five five five o one").
pub const EN_DIGIT_O: &str = "o";
/// en "oh" / "o" before a scale word: the interjection, never a zero
/// multiplier ("oh thousand five hundred dollars").
pub const EN_INTERJECTION_ZEROS: &[&str] = &[EN_DIGIT_OH, EN_DIGIT_O];

/// The smallest round number a dictated digit group may follow: "eight
/// hundred | five five five" (#12460).
pub const ROUND_BEFORE_GROUP_MIN: i64 = 100;

/// The fewest lone digit words after a round number's unit that make that
/// unit open a digit group: "eight hundred | five five five" yes, a year and
/// a count ("two thousand nine two companies") no (#12460).
pub const DIGIT_GROUP_MIN_FOLLOWERS: usize = 2;

/// The one-word percent of the languages whose article is also "one", besides
/// [`crate::w2n_sentence::is_percent_word`]'s: no "prosent", hu "százalék", tr
/// "yüzde", fa, hi, bn (el "τοις εκατό" is a phrase: `percent_phrase`). Normalised, as the walker compares them (#7064).
pub const ARTICLE_PERCENT_WORDS: &[&str] =
    &["prosent", "szazalek", "yuzde", "درصد", "प्रतिशत", "শতাংশ"];

/// The `to=` modes a sentence pre-pass runs in.
pub const TO_CARDINAL: &str = "cardinal";
pub const TO_YEAR: &str = "year";
pub const TO_CURRENCY: &str = "currency";
pub const TO_ORDINAL: &str = "ordinal";

/// The smallest scale word a figure joins in a sentence ("25 mila" -> 25000,
/// "2 millones" -> 2000000): the thousand. The hundred stays out, fr "3 cents"
/// is no 300 (#7257).
pub const MIN_FIGURE_SCALE: i64 = 1_000;

/// ro "și jumătate" (and a half) after a scale word: "două milioane și
/// jumătate" (#7257).
pub const RO_AND_WORD: &str = "și";
pub const RO_HALF_WORD: &str = "jumătate";

/// en "point": the decimal mark that is also a noun.
pub const EN_POINT: &str = "point";
/// The words after which en "point" is the noun, not a decimal mark: a
/// determiner, a possessive or an adjective that takes the noun ("at this point
/// two people", "my point one is this", "a good point two"). The list of
/// gladia-normalization's gladia-4 reader (`_POINT_NOUN_LEADS`,
/// gladiaio/normalization#176), so the transcript and the WER reader read the
/// same words the same way (#7257).
pub const EN_POINT_NOUN_LEADS: &[&str] = &[
    "a", "another", "any", "each", "every", "fair", "final", "good", "her", "his", "its", "key",
    "last", "main", "my", "next", "no", "our", "same", "that", "the", "their", "this", "turning",
    "valid", "which", "whose", "your",
];
/// The marks that end a sentence: a capital after one is the sentence's, not
/// a name's ("Point five percent" opens a sentence; "West Point" is a name).
pub const SENTENCE_END_MARKS: &[char] = &['.', '!', '?'];
/// en "and" between two numbers.
pub const EN_AND: &str = "and";
/// The words before a lone en "one" that make it the first number of a pair
/// joined by "and": "between one and two hundred" (#7257).
pub const EN_PAIR_LEADS: &[&str] = &["between"];

/// The Nordic "and" that joins the groups of one number: da/no "nitten hundrede
/// og halvfems", sv "två tusen och tjugo" (#7257).
pub const DA_NO_AND: &str = "og";
pub const SV_AND: &str = "och";
/// The unaccented one that is also the article: after "og" behind a thousand
/// it is the article of what follows ("tusind og et par"), as
/// gladia-normalization's gladia-4 reader reads it (`_parse_after_thousand`).
/// The stressed "én" / "ét" stays the number (#7257).
pub const NORDIC_ARTICLE_ONES: &[&str] = &["en", "et", "ett", "ei"];
/// The smallest scale an "og" + article one after it splits from: the thousand
/// ("tusind og et par"); after the hundred it is the unit ("hundrede og en" =
/// 101) (#7257).
pub const NORDIC_ARTICLE_SPLIT_SCALE: i64 = 1_000;
/// The smallest scale word: a word that multiplies the number before it. A
/// group after "og" that one follows is a number of its own when it reaches
/// the scale of the group before ("fem tusind og seks tusind") (#7257).
pub const NORDIC_MIN_SCALE: i64 = 100;
/// The step between the scales above the hundred: thousand, million, billion.
pub const NORDIC_SCALE_STEP: i64 = 1_000;
/// The tens a da unit + "og" joins ("en og tyve" = 21): 20 to 90, multiples of
/// ten (#7257).
pub const NORDIC_TENS_MIN: i64 = 20;
pub const NORDIC_TENS_MAX: i64 = 90;
pub const NORDIC_TENS_STEP: i64 = 10;
/// The units before "og" in that order: 1 to 9.
pub const NORDIC_UNIT_MAX: i64 = 9;

/// The 1st and 2nd that are also everyday words: "for første gang", "de andre
/// barna" (the other children), "noget andet". Like en "first" / "second", they
/// read as a rank only next to a month ("den første maj"), as gladia-4 reads
/// them (#7257).
pub const DA_AMBIGUOUS_RANKS: &[&str] = &["første", "anden", "andet"];
pub const NO_AMBIGUOUS_RANKS: &[&str] = &["første", "andre", "annen", "annet"];
pub const SV_AMBIGUOUS_RANKS: &[&str] = &["första", "andra", "andre"];

/// Month names, for the date reading of those ranks, diacritics stripped as
/// `normalize` does (#7257).
pub const DA_MONTHS: &str =
    "januar februar marts april maj juni juli august september oktober november december";
pub const NO_MONTHS: &str =
    "januar februar mars april mai juni juli august september oktober november desember";
pub const SV_MONTHS: &str =
    "januari februari mars april maj juni juli augusti september oktober november december";

/// ro ordinals, read as gladia-normalization's gladia-4 reader reads them
/// (#7257): after the article "al" (masculine) or "a" (feminine), also behind
/// "de-" ("cel de-al doilea", "cea de-a doua"), written as Romanian writes them
/// in figures, "al 3-lea", "a 2-a".
pub const RO_ORDINAL_ARTICLE_MASCULINE: &str = "al";
pub const RO_ORDINAL_ARTICLE_FEMININE: &str = "a";
/// The "de" glued before the article ("de-al", "de-a"), as `normalize` leaves
/// it: the hyphen between two letters is a space.
pub const RO_ORDINAL_ARTICLE_DE: &str = "de ";
/// The last letters of a spoken ordinal after each article: "treilea",
/// "douăzecilea"; "doua", "opta", "cincea".
pub const RO_ORDINAL_ENDING_MASCULINE: &str = "lea";
pub const RO_ORDINAL_ENDING_FEMININE: &str = "a";
/// What follows the figures: "al 3-lea", "a 2-a".
pub const RO_ORDINAL_SUFFIX_MASCULINE: &str = "-lea";
pub const RO_ORDINAL_SUFFIX_FEMININE: &str = "-a";
/// The most words an ordinal after its article spans: "al o sută douăzeci și
/// unulea" (121st).
pub const RO_ORDINAL_MAX_WORDS: usize = 5;
/// "a opta" is also the infinitive "to opt", which "pentru" follows ("a opta
/// pentru"): there it stays a word.
pub const RO_OPT_VERB: &str = "opta";
pub const RO_OPT_VERB_OBJECT: &str = "pentru";
/// A capitalised word before "al" / "a" names a person ("Carol al doilea"):
/// a regnal name stays in words, as gladia-4 writes it. These capitalised
/// words open a sentence instead ("E al treilea"), and their ordinal is read.
pub const RO_ORDINAL_SENTENCE_OPENERS: &str = "e este era sunt erau va fi a ai am au apoi";
/// The definite article's endings of a noun ("Capitolul", "Partea", "Clasa"):
/// a sentence's first word ending so is a noun, not a name ("Carol").
pub const RO_DEFINITE_ENDINGS: &str = "ul a le lui ului";
/// The marks that end a sentence: the word after one opens the next.
pub const RO_SENTENCE_MARKS: &str = ".!?";

/// en and de: a regnal name said in words keeps its ordinal in words, a
/// capitalised name, its article, then a capitalised ordinal ("Henry the
/// Fifth", "Ludwig der Vierzehnte", "unter Karl dem Fünften"), as gladia-4
/// writes it (#7257). The articles that may stand between them, per language.
pub const EN_REGNAL_ARTICLES: &str = "the";
pub const DE_REGNAL_ARTICLES: &str = "der dem den des";
/// Capitalised words before the article that open a clause, not name a ruler
/// ("On the Fifth of May", "Vor dem Fünften Mai"), and the month and weekday
/// names a date says before its ordinal ("June the Fifth", "May the Fourth",
/// "Montag den Fünften Mai"): there the ordinal is read as before. Normalised,
/// as `regnal_spans` compares them ("März" is "marz").
pub const EN_REGNAL_NOT_NAMES: &str =
    "on in at by for from of to until since before after and but \
     or is was it this that what when january february march april may june july august \
     september october november december monday tuesday wednesday thursday friday saturday sunday";
pub const DE_REGNAL_NOT_NAMES: &str = "am im an in zum zur bis seit vor nach von mit bei fur und \
     aber oder ist war es das was wenn ab januar februar marz april mai juni juli august \
     september oktober november dezember montag dienstag mittwoch donnerstag freitag samstag \
     sonnabend sonntag";

/// da, no, sv and nl say a ruler's ordinal after "den" / "de", in lower case
/// in the Nordic languages ("Christian den tiende", "Harald den femte", "Karl
/// den tolfte", "Willem de Derde") (#7257). The capitalised words before the
/// article that open a clause or name a date are no ruler: "I den femte
/// måned", "Op de derde dag", "Maj den femte".
pub const NORDIC_REGNAL_ARTICLES: &str = "den";
pub const NL_REGNAL_ARTICLES: &str = "de";
/// The Nordic rule takes only the names rulers bore: a lower-case ordinal
/// after "den" is also a date ("København den første maj"), so any other
/// capitalised word before it is a place or a person, not a ruler. Written as
/// `normalize` gives them ("å" and "ø" are kept).
pub const NORDIC_REGNAL_NAMES: &str = "christian frederik fredrik frederick gustav gustaf karl \
     carl erik haakon håkon hakon olav olaf harald valdemar magnus kristian oscar oskar johan \
     hans knud knut sigismund margrethe kristina christina adolf sverre eirik";
pub const NL_REGNAL_NOT_NAMES: &str = "op in aan van met voor na tot bij om en maar of is was het \
     dat wat als januari februari maart april mei juni juli augustus september oktober november \
     december maandag dinsdag woensdag donderdag vrijdag zaterdag zondag";
/// ar: a ruler's name, then the ordinal with its article ("لويس الرابع عشر",
/// Louis XIV): the names of European rulers and popes Arabic news says so.
/// Written as `normalize` gives them: the hamza of "أ"/"إ" is dropped.
pub const AR_REGNAL_NAMES: &str =
    "لويس هنري شارل جورج فيليب ادوارد ريتشارد وليام نابليون فرديناند الفونسو بيوس بنديكت يوحنا";
/// The Arabic definite article an ordinal after a ruler's name opens with.
pub const AR_DEFINITE_ARTICLE: &str = "ال";

/// es, pt, fr, it, fi: a ruler's name said with its number right after it, no
/// article ("Felipe sexto", "Alfonso trece", "João sexto", "Louis quatorze",
/// "Vittorio Emanuele terzo", "Kaarle kahdestoista") keeps the number in words,
/// as gladia-4 writes it (#7257). A cardinal follows any name there ("Alfonso
/// trece"), so only the given names rulers and popes bore count, normalised as
/// `regnal_spans` compares them; a common first name alone ("Juan", "Jean",
/// "Giovanni") is left out, since "Juan tres" is more often a name and a count.
pub const ES_REGNAL_NAMES: &str = "alfonso felipe fernando carlos enrique isabel juana sancho \
     ramiro pio benedicto gregorio leon luis jaime";
pub const PT_REGNAL_NAMES: &str =
    "joao afonso manuel sebastiao carlos luis pio bento gregorio leao";
pub const FR_REGNAL_NAMES: &str = "louis henri charles philippe francois napoleon pie benoit \
     leon gregoire clovis childeric dagobert";
pub const IT_REGNAL_NAMES: &str = "emanuele vittorio umberto luigi carlo enrico pio benedetto \
     gregorio leone paolo ferdinando federico elisabetta";
pub const FI_REGNAL_NAMES: &str = "kaarle kustaa eerik juhana aleksanteri nikolai fredrik adolf";
/// The largest cardinal a ruler's number is said as (es "Alfonso trece", fr
/// "Louis dix-huit"; popes reach "Jean vingt-trois"): a larger one after a
/// name is an amount.
pub const REGNAL_CARDINAL_MAX: i64 = 30;

/// fr of Belgium and Switzerland: the tens 70, 80 and 90 said in one word
/// ("septante", "huitante" / "octante", "nonante"), as gladia-4 reads them
/// (#7257). Respelled into the tens the walk reads ("nonante-neuf" = 99).
pub const FR_REGIONAL_TENS: &[(&str, i64)] = &[
    ("septante", 70),
    ("huitante", 80),
    ("octante", 80),
    ("nonante", 90),
];
/// "septante et un": the "et" before the unit one, as "soixante et un".
pub const FR_AND_WORD: &str = "et";
/// The hyphen of a compound ("nonante-neuf").
pub const FR_COMPOUND_HYPHEN: char = '-';
/// The largest unit a regional tens takes ("nonante-neuf").
pub const FR_MAX_UNIT: i64 = 9;

/// Number words that are something else in a set phrase, kept in words as
/// gladia-4 keeps them (#7257):
/// - es "una vez" (once): "pagué cien una vez" is 100, then "once";
pub const ES_ONCE_ONE: &str = "una";
pub const ES_ONCE_TIME: &str = "vez";
/// - fi "yhdessä" (together), unless the noun after it agrees with it
///   ("yhdessä päivässä", in one day): that noun ends in the same case;
pub const FI_TOGETHER: &str = "yhdessä";
pub const FI_INESSIVE_ENDINGS: &[&str] = &["ssä", "ssa"];
/// - vi "Nam" (south, "Việt Nam"): the number five is "năm", with its breve;
pub const VI_SOUTH: &str = "nam";
/// vi "năm", "five" and "year": the year word before a year said in words
/// ("năm hai nghìn hai mươi bốn", how num2words2 renders a year) or written
/// ("năm 2024"), and in "năm nay" (this year), "năm ngoái" (last year),
/// "năm mới" (new year) (#12593).
pub const VI_YEAR: &str = "năm";
/// vi "thousand", both spellings: a year said in words has it second.
pub const VI_THOUSANDS: &[&str] = &["nghìn", "ngàn"];
/// The words after "năm" that make it "year": this, last, new.
pub const VI_YEAR_DEIXIS: &[&str] = &["nay", "ngoái", "mới"];
/// The count before "nghìn" in a year said in words: one digit ("năm hai
/// nghìn"); "năm trăm nghìn" is 500000, "năm mươi nghìn" 50000 (#12593).
pub const VI_YEAR_THOUSANDS_MAX: i64 = 9;
/// Digits of a year written in figures after "năm" ("năm 2024").
pub const VI_YEAR_FIGURE_DIGITS: usize = 4;
/// - ro "mii" (thousands) with no count before it: "au venit mii de oameni";
pub const RO_THOUSANDS_PLURAL: &str = "mii";
/// How far back the count of "mii" may sit: the word before, or the one
/// before "de" ("douăzeci de mii").
pub const RO_COUNT_REACH: usize = 2;
/// - ar "واحد من" (one of): "جاء واحد من الطلاب", one of the students.
pub const AR_ONE: &str = "واحد";
pub const AR_OF: &str = "من";

/// The word that is both "one" and the article is the count, as gladia-4
/// reads it (#7257):
/// - said alone ("uno", "one"): nothing for an article to go with;
/// - beside an arithmetic word with a number on its other side ("uno più uno
///   fa due", "two minus one"); normalised. "un plus grand" keeps the article,
///   and fr "fois" is out: "il était une fois trois" is "once";
///   Keyed by language: fr "mais" is "but", pt "mais" is "plus".
pub const ARITHMETIC_WORDS: &[(&str, &str)] = &[
    ("en", "plus minus times"),
    ("fr", "plus moins"),
    ("it", "piu meno diviso"),
    ("es", "mas menos"),
    ("pt", "mais menos vezes"),
    ("ca", "mes menys"),
];
/// - after "<number> to" (en, a score or a ratio: "two to one");
pub const EN_SCORE_WORD: &str = "to";
/// "of" after the word for one makes it the pronoun ("two plus one of the
/// managers", es "dos más una de mis amigas"): en, es/pt/fr, it.
pub const ONE_OF_WORDS: &str = "of de di";
/// - before "de" and a month (es, pt "el uno de mayo"), as before a month.
pub const DATE_OF_WORD: &str = "de";

/// Two numbers said back to back stay two (#7257, gladia-4):
/// - a scale group, then a count with a scale as large ("tres mil cuatro mil
///   personas" = "3000 4000 personas"): the second count starts a number;
///   at most this many count words sit between the two scale words;
pub const CUT_COUNT_MAX_WORDS: usize = 3;
/// - two round tens of 10 to 90 before a currency ("zwanzig dreißig Euro" =
///   "20 30 Euro"): no year is said before a currency.
pub const CUT_PAIR_MIN: i64 = 10;
pub const CUT_PAIR_MAX: i64 = 99;
/// The languages of each rule: a count before its scale (not ha "dubu
/// biyu"), and no spoken price of two tens (en "twelve fifty euros").
pub const CUT_SCALE_LANGS: &[&str] = &["es", "pt", "it", "fr", "ca", "gl"];
pub const CUT_PAIR_LANGS: &[&str] = &["de"];
/// The hundred word, which the cut never parts from its count.
pub const CUT_HUNDRED: i64 = 100;
/// The smallest scale word the first rule cuts after.
pub const CUT_MIN_SCALE: i64 = 1_000;

/// ro "întâi" (first) before a month is the day: "pe întâi decembrie" = "pe 1
/// decembrie" (#7257). Elsewhere it is mostly the adverb ("mai întâi").
pub const RO_FIRST_DAY_WORD: &str = "întâi";
pub const RO_FIRST_DAY_FIGURE: &str = "1";
/// "mai" is May and the adverb "more / still" ("Întâi mai verificăm"): after
/// "întâi" it is the month only at a clause's end or before a figure.
pub const RO_MONTH_MAY: &str = "mai";
/// The ending of the cardinals "două" / "nouă", which `normalize` strips to the
/// feminine ordinals' "doua" / "noua": "a două accidente" is a genitive.
pub const RO_CARDINAL_FEMININE_END: char = 'ă';
/// Month names, diacritics stripped as `normalize` does.
pub const RO_MONTHS: &str =
    "ianuarie februarie martie aprilie mai iunie iulie august septembrie octombrie noiembrie decembrie";

/// ro tens and unit said fast as one word: "douăzecișicinci" (the tens, "și",
/// the unit) and the fused fives "douășcinci", "treișcinci", "patrușcinci"
/// (the unit of the tens, "ș", "cinci") (#7257).
pub const RO_FUSED_FIVE_TAIL: &str = "șcinci";
/// The five that tail stands for.
pub const RO_FUSED_FIVE_WORD: &str = "cinci";
/// The tens place and the hundred a glued tens and unit stay below.
pub const RO_TENS: i64 = 10;
pub const RO_HUNDRED: i64 = 100;

/// ro "două-trei zile": two numbers joined by a hyphen are a range, written
/// "2-3" (#7257).
pub const RO_RANGE_HYPHEN: char = '-';

/// hu "hét", normalized: 7, and the week ("egy hét múlva", in a week; "két
/// hét", two weeks) (#12761).
pub const HU_WEEK: &str = "het";
