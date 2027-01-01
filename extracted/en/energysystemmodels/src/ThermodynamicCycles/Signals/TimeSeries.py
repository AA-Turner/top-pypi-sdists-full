# -*- coding: utf-8 -*-
"""Séries chronologiques mesurées : lecture, détection, agrégation, restitution.

Une classe, ``TimeSeriesTable``, qui :

1. **lit** un fichier Excel (``.xlsx``/``.xls``/``.xlsm``/``.ods``) ou texte
   (``.csv``/``.txt``/``.tsv``) — séparateur, décimale et format de date sont
   devinés, pas imposés ;
2. **détecte** la colonne de temps (type date, texte datable, ou numérique
   croissant dont le nom évoque le temps) puis **chaque série** (toute colonne
   numérique, y compris « 12,5 » à virgule française) ;
3. **agrège** à volonté (``resample``) : pas de temps de sortie libre
   (« 15min », « 1h », « 1D », « MS »…), une ou plusieurs méthodes par série
   (moyenne, somme, min, max, médiane, écart-type, premier, dernier, nombre ;
   depuis le 2026-12-02, en option : moyenne PONDÉRÉE PAR LA DURÉE, intégrale
   valeur × h, heures de fonctionnement — convention palier, paliers coupés
   aux bornes, pas irréguliers exacts — et percentiles P10/P90 des échantillons) ;
4. **restitue** les séries agrégées (DataFrame, dict, CSV, Excel) ou les rejoue
   pas à pas (``TimeSeriesPlayer``) pour alimenter un modèle quasi statique.

Choix de la méthode par défaut — pas une constante physique, une règle de bon
sens vérifiable : une grandeur **cumulée sur le pas** (énergie kWh, volume m³,
quantité…) se **somme** quand on agrège ; une grandeur **instantanée** (température,
débit, puissance, pression…) se **moyenne**. La règle lit l'unité/le nom de la
colonne (``kWh``, ``Wh``, ``m3``, ``énergie``…) ; l'utilisateur la surcharge
série par série. Aucune hypothèse silencieuse : ``SeriesInfo.default_method``
et ``SeriesInfo.reason`` disent ce qui a été choisi et pourquoi. Depuis le
23/12/2026, les unités « par » (€/MWh, m³/h, kWh/m²), les prix et ratios, les
puissances et les index de compteur ne sont plus additionnés, et les mots de
cumul ne sont plus cherchés à l'intérieur d'un autre (« rain » dans « drain ») ;
``regle_methodes="historique"`` rend l'ancienne règle.

Horodatages : deux lignes au même instant (l'heure répétée du passage à l'heure
d'hiver, en heure locale sans fuseau) ne sont plus supprimées en silence. Le
défaut garde la première et AVERTIT (``TimeSeriesWarning``, ``notes``) ;
``doublons`` offre les autres choix (:data:`DUPLICATE_POLICIES`).

5. **trace** les séries (``plot``) et leur **monotone** (``duration_curve``,
   ``plot_duration_curve``) : valeurs classées par ordre décroissant, pondérées
   par la durée de chaque pas.

Le module est headless : aucun import Qt, et matplotlib n'est importé que dans
les fonctions de tracé, via ``matplotlib.figure.Figure`` (jamais ``pyplot``).
"""
from __future__ import annotations

import csv
import io
import os
import re
import unicodedata
import warnings
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Union

import numpy as np
import pandas as pd

#: méthodes d'agrégation disponibles → nom pandas
AGGREGATIONS = {
    "mean": "mean",
    "sum": "sum",
    "min": "min",
    "max": "max",
    "median": "median",
    "std": "std",
    "first": "first",
    "last": "last",
    "count": "count",
    # -- méthodes pondérées par la durée (convention palier, voir _time_weighted)
    "time_mean": None,
    "integral_h": None,
    "hours_on": None,
    # -- percentiles des ÉCHANTILLONS (non pondérés par la durée)
    "p10": None,
    "p90": None,
    # -- débit moyen d'un CUMUL : somme du pas ÷ durée du pas (voir _mean_rate)
    "rate_h": None,
    "rate_min": None,
    "rate_s": None,
}

#: méthodes calculées hors pandas (valeur None dans AGGREGATIONS)
TIME_WEIGHTED = ("time_mean", "integral_h", "hours_on")
_PERCENTILES = {"p10": 0.10, "p90": 0.90}
#: débit moyen d'une grandeur cumulée (m³, kWh…) : secondes de l'unité de temps du débit
MEAN_RATES = {"rate_h": 3600.0, "rate_min": 60.0, "rate_s": 1.0}

#: libellés français pour l'IHM
AGGREGATION_LABELS = {
    "mean": "Moyenne",
    "sum": "Somme",
    "min": "Minimum",
    "max": "Maximum",
    "median": "Médiane",
    "std": "Écart-type",
    "first": "Premier",
    "last": "Dernier",
    "count": "Nombre de points",
    "time_mean": "Moyenne pondérée par la durée",
    "integral_h": "Intégrale (valeur × h)",
    "hours_on": "Heures de fonctionnement (> 0)",
    "p10": "Percentile 10 (échantillons)",
    "p90": "Percentile 90 (échantillons)",
    "rate_h": "Débit moyen horaire (somme ÷ heures du pas)",
    "rate_min": "Débit moyen par minute (somme ÷ minutes du pas)",
    "rate_s": "Débit moyen par seconde (somme ÷ secondes du pas)",
}

#: traitement des trous (valeurs manquantes) avant ou après agrégation
FILL_METHODS = ("none", "ffill", "bfill", "interpolate", "zero")

#: traitement des lignes au même horodatage → libellé français
DUPLICATE_POLICIES = {
    "garder": "Garder la première ligne (avertir)",
    "cumuler": "Cumuler (somme ou moyenne selon la série)",
    "refuser": "Refuser le fichier",
    "changement_heure": "Heure locale : changement d'heure",
}

#: règle de détection de la méthode par défaut
METHOD_RULES = ("mots_entiers", "historique")

#: fuseau des heures locales et des décalages mélangés (+01:00 / +02:00)
DEFAULT_TIMEZONE = "Europe/Paris"

_TIME_NAME_HINTS = ("date", "time", "temps", "heure", "horodat", "timestamp",
                    "datetime", "instant", "jour", "periode", "période")
# grandeurs cumulées sur le pas → somme à l'agrégation (unité ou mot-clé du nom)
_EXTENSIVE_TOKENS = ("kwh", "mwh", "wh", "gwh", "m3", "m³", "nm3", "litre",
                     "liter", "energie", "énergie", "energy", "volume", "conso",
                     "consommation", "quantite", "quantité", "kj", "mj", "gj",
                     "kgh2o", "tonne", "pluie", "rain", "precip")


def _strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text)
                   if unicodedata.category(c) != "Mn")


def safe_name(name: str) -> str:
    """Nom utilisable comme identifiant d'attribut (signal) : sans accent ni espace."""
    s = _strip_accents(str(name)).strip()
    s = re.sub(r"[^0-9A-Za-z_]+", "_", s).strip("_")
    if not s:
        s = "serie"
    if s[0].isdigit():
        s = "s_" + s
    return s


@dataclass
class SeriesInfo:
    """Ce que la détection a trouvé pour UNE série."""
    name: str                       # nom d'origine (colonne du fichier)
    key: str                        # identifiant sûr (attribut de signal)
    n_valid: int = 0
    n_missing: int = 0
    minimum: Optional[float] = None
    maximum: Optional[float] = None
    mean: Optional[float] = None
    default_method: str = "mean"
    reason: str = ""


class TimeSeriesError(ValueError):
    """Fichier illisible ou sans série exploitable : message à destination de l'ingénieur."""


class TimeSeriesWarning(UserWarning):
    """Lecture possible, mais avec une perte ou une conversion à connaître."""


# ---------------------------------------------------------------------------
# Lecture
# ---------------------------------------------------------------------------
def _read_text_table(path: str, sep: Optional[str], decimal: Optional[str],
                     encoding: Optional[str]) -> pd.DataFrame:
    raw = None
    enc_used = None
    for enc in ([encoding] if encoding else ["utf-8-sig", "cp1252", "latin-1"]):
        try:
            with open(path, "r", encoding=enc, newline="") as fh:
                raw = fh.read()
            enc_used = enc
            break
        except UnicodeDecodeError:
            continue
    if raw is None:
        raise TimeSeriesError("Encodage du fichier non reconnu : %s" % path)
    if not raw.strip():
        raise TimeSeriesError("Fichier vide : %s" % path)
    sample = "\n".join(raw.splitlines()[:50])
    if sep is None:
        try:
            sep = csv.Sniffer().sniff(sample, delimiters=";,\t|").delimiter
        except csv.Error:
            sep = ";" if sample.count(";") >= sample.count(",") else ","
    if decimal is None:
        # virgule décimale si le séparateur est « ; » ou tab et que des « 12,5 » apparaissent
        decimal = "," if (sep != "," and re.search(r"\d,\d", sample)) else "."
    return pd.read_csv(io.StringIO(raw), sep=sep, decimal=decimal, engine="python")


def _read_table(path: str, sheet=None, sep=None, decimal=None, encoding=None) -> pd.DataFrame:
    if not os.path.isfile(path):
        raise TimeSeriesError("Fichier introuvable : %s" % path)
    ext = os.path.splitext(path)[1].lower()
    if ext in (".xlsx", ".xlsm", ".xls", ".ods"):
        return _read_sheet(path, 0 if sheet in (None, "") else sheet)
    if ext in (".csv", ".txt", ".tsv", ".dat", ""):
        return _read_text_table(path, sep or ("\t" if ext == ".tsv" else None),
                                decimal, encoding)
    raise TimeSeriesError("Format non géré (%s) : attendu .xlsx, .xls, .ods, .csv, .txt" % ext)


def _read_sheet(book, sheet) -> pd.DataFrame:
    """Une feuille. Si des lignes de titre précèdent le tableau, ses en-têtes sont
    cherchés plus bas : la 1re ligne de textes suivie d'une ligne de valeurs."""
    df = pd.read_excel(book, sheet_name=sheet)
    sans_nom = sum(str(c).startswith("Unnamed:") for c in df.columns)
    if sans_nom == 0 or 2 * sans_nom < len(df.columns):
        return df
    haut = pd.read_excel(book, sheet_name=sheet, header=None, nrows=40)
    pleines = [i for i in range(len(haut)) if haut.iloc[i].notna().sum() >= 2]
    for i, suivante in zip(pleines, pleines[1:]):
        entetes = haut.iloc[i].dropna()
        if all(isinstance(v, str) for v in entetes) and any(
                not isinstance(v, str) or re.match(r"\s*[-+]?\d", v)
                for v in haut.iloc[suivante].dropna()):
            lu = pd.read_excel(book, sheet_name=sheet, header=i)
            return lu.loc[:, [c for c in lu.columns if not (
                str(c).startswith("Unnamed:") and lu[c].isna().all())]]
    return df


def _time_of_day(col: pd.Series) -> Optional[pd.Series]:
    """Durées depuis minuit d'une colonne « Heure » (08:15, 8h15, heure Excel), sinon None."""
    if pd.api.types.is_numeric_dtype(col) or pd.api.types.is_datetime64_any_dtype(col):
        return None
    txt = col.map(lambda v: str(v).strip(), na_action="ignore").astype("string")
    m = txt.str.extract(r"^(\d{1,2})\s*[:hH]\s*(\d{2})?(?::(\d{2})(?:\.\d+)?)?$")
    if col.notna().sum() == 0 or m[0].notna().sum() < col.notna().sum():
        return None
    h, mn, s = (pd.to_numeric(m[k]).fillna(0).astype(float) for k in (0, 1, 2))
    return pd.to_timedelta(h * 3600 + mn * 60 + s, unit="s").where(m[0].notna())


def sheet_names(path: str) -> List[str]:
    """Feuilles d'un classeur Excel ([] pour un fichier texte)."""
    if os.path.splitext(path)[1].lower() in (".xlsx", ".xlsm", ".xls", ".ods"):
        with pd.ExcelFile(path) as classeur:        # refermé : sinon Windows verrouille le fichier
            return [str(s) for s in classeur.sheet_names]
    return []


def _to_numeric(col: pd.Series) -> Optional[pd.Series]:
    """Convertit une colonne en numérique (virgule française, espaces, unités collées
    exclues). Rend None si moins de 60 % des valeurs non vides sont numériques."""
    if pd.api.types.is_bool_dtype(col):
        return None
    if pd.api.types.is_numeric_dtype(col):
        return col.astype(float)
    if pd.api.types.is_datetime64_any_dtype(col):
        return None
    txt = col.astype("string").str.strip().str.replace(" ", "", regex=False)
    txt = txt.str.replace(" ", "", regex=False).str.replace(",", ".", regex=False)
    num = pd.to_numeric(txt, errors="coerce")
    filled = col.notna() & (txt != "")
    if filled.sum() == 0 or num[filled].notna().mean() < 0.6:
        return None
    return num.astype(float)


def _parse_mixed_offsets(col: pd.Series, dayfirst: bool, timezone: str) -> pd.Series:
    """Dates texte à décalages différents (« +02:00 » puis « +01:00 ») : mêmes
    instants, exprimés dans ``timezone``. Refuse un mélange avec et sans décalage."""
    txt = col.dropna().astype(str).str.strip()
    txt = txt[txt != ""]
    offset = txt.str.contains(r"\d{2}:\d{2}.*(?:Z|[+-]\d{2}(?::?\d{2})?)$", regex=True)
    if not offset.all():
        raise TimeSeriesError(
            "Colonne de temps « %s » : %d date(s) sans décalage horaire parmi des dates "
            "avec décalage (ex. « %s ») ; instants indéterminés."
            % (col.name, int((~offset).sum()), txt[~offset].iloc[0]))
    parsed = pd.to_datetime(col, errors="coerce", dayfirst=dayfirst, format="mixed", utc=True)
    return parsed.dt.tz_convert(_timezone(timezone))


def _timezone(name: str):
    """Fuseau vérifié : nom IANA (« Europe/Paris », « UTC »…)."""
    try:
        return pd.Timestamp("2000-01-01", tz=name).tz
    except Exception:
        raise TimeSeriesError("Fuseau horaire inconnu « %s » (ex. Europe/Paris, UTC)." % name)


def _try_datetime(col: pd.Series, timezone: str = DEFAULT_TIMEZONE,
                  notes: Optional[List[str]] = None) -> Optional[pd.Series]:
    if pd.api.types.is_datetime64_any_dtype(col):
        return col
    if pd.api.types.is_numeric_dtype(col) or pd.api.types.is_bool_dtype(col):
        return None
    sample = col.dropna().astype(str).head(200)
    if sample.empty:
        return None
    # jour d'abord (usage français) sauf si le texte est ISO (AAAA-MM-JJ)
    iso = sample.str.match(r"^\d{4}-\d{2}-\d{2}").mean() > 0.9
    mixed = False
    try:
        parsed = pd.to_datetime(col, errors="coerce", dayfirst=not iso, format="mixed")
        mixed = parsed.dtype == object          # pandas 2 : décalages mélangés
    except ValueError as e:                     # pandas 3 : « Mixed timezones detected »
        if "tz-" not in str(e) and "timezone" not in str(e).lower():
            raise
        mixed = True
    if mixed:
        parsed = _parse_mixed_offsets(col, not iso, timezone)
    if parsed.notna().sum() < 0.8 * col.notna().sum():
        return None
    if mixed and notes is not None:
        notes.append("Colonne de temps « %s » : décalages horaires différents, instants "
                     "convertis en heure de %s." % (col.name, timezone))
    return parsed


def _default_method_historique(name: str):
    """Règle d'avant le 23/12/2026 : un mot de cumul n'importe où dans le nom."""
    low = _strip_accents(str(name)).lower()
    for tok in _EXTENSIVE_TOKENS:
        if _strip_accents(tok) in low:
            return "sum", "grandeur cumulée sur le pas (« %s » dans le nom) : somme" % tok
    return "mean", "grandeur instantanée : moyenne"


# Motifs de la règle « mots entiers », lus sur le nom sans accent, en minuscules,
# exposants ramenés aux chiffres. « L » : pas de lettre avant ; « R » : ni après.
_L, _R = r"(?<![a-z])", r"(?![a-z0-9])"
_PER_UNITS = (r"(?:heures?|hours?|h|jours?|days?|j|d|minutes?|min|mn|secondes?|s|mois|an|"
              r"m2|m3|nm3|[kmgt]?wh|[kmg]?w|kg|tonnes?|t|dju|degj)")
#: unité « par » écrite avec un trait, le mot « par », un souligné ou collée
_RATE = re.compile(
    r"/\s*\(?\s*" + _PER_UNITS + _R
    + r"|\bpar\s+" + _PER_UNITS + _R
    + r"|(?:" + _L + r"(?:eur|euros?|kwh|mwh|gwh|wh|n?m3|kg|litres?|l|tonnes?|t|[kmg]j)|€)"
      r"[_ ](?:h|m2|m3|nm3|kwh|mwh|kg)" + _R
    + r"|m3(?:h|s|j|min)" + _R + r"|[kmg]?wh(?:h|m2|m3)" + _R)
_RATIO = re.compile(_L + r"(?:prix|prices?|cop|scop|eer|seer|ratios?|rendements?)" + r"(?![a-z])")
_METER_INDEX = re.compile(_L + r"(?:index|totali[sz]ateurs?|totalizers?)" + r"(?![a-z])")
_CUMULATED_UNIT = re.compile(r"[kmgt]wh|" + _L + r"wh(?![a-z])|m3(?![0-9])|"
                             + _L + r"(?:[kmg]j|kgh2o|litres?|liters?|tonnes?)(?![a-z])")
_POWER_UNIT = re.compile(_L + r"(?:[kmg]w(?:c|e|f|th|el|elec)?|w|[km]?va|[km]?var)" + _R)
_INSTANT_WORD = re.compile(_L + r"(?:debits?|flow|puissances?|power|temp|temperatures?|"
                           r"pressions?|pressure|vitesses?)(?![a-z])")
_CUMULATED_WORD = re.compile(_L + r"(?:energie|energy|volume|consommation|quantite|pluie|"
                             r"precip|conso(?!l)|rain(?![a-z])|rainfall)")


def _default_method(name: str):
    """Méthode par défaut et sa raison. Ne revient que sur les noms que la règle
    historique additionnait : toute autre série garde la moyenne."""
    method, why = _default_method_historique(name)
    if method != "sum":
        return method, why
    raw = _strip_accents(str(name)).replace("³", "3").replace("²", "2")
    low = raw.lower()
    # « ConsoGaz » : mots séparés par la casse
    words = low + " | " + re.sub(r"(?<=[a-z])(?=[A-Z])", " ", raw).lower()

    def found(pattern, text=low):
        m = pattern.search(text)
        return m.group(0).strip() if m else None

    tok = found(_RATE)
    if tok:
        return "mean", "grandeur rapportée à une autre (« %s ») : moyenne" % tok
    tok = found(_RATIO)
    if tok:
        return "mean", "prix ou ratio (« %s ») : moyenne" % tok
    tok = found(_METER_INDEX)
    if tok:
        return "last", "index de compteur (« %s ») : dernier relevé du pas" % tok
    tok = found(_CUMULATED_UNIT, words)
    if tok:
        return "sum", "grandeur cumulée sur le pas (« %s » dans le nom) : somme" % tok
    tok = found(_POWER_UNIT) or found(_INSTANT_WORD, words)
    if tok:
        return "mean", "grandeur instantanée (« %s ») : moyenne" % tok
    tok = found(_CUMULATED_WORD, words)
    if tok:
        return "sum", "grandeur cumulée sur le pas (« %s » dans le nom) : somme" % tok
    return "mean", "grandeur instantanée : moyenne"


# ---------------------------------------------------------------------------
# Classe principale
# ---------------------------------------------------------------------------
class TimeSeriesTable:
    """Table de séries chronologiques indexée par le temps.

    Construction : ``TimeSeriesTable.from_file(chemin)`` ou
    ``TimeSeriesTable.from_dataframe(df)``.

    Attributs utiles : ``data`` (DataFrame, index temporel), ``series``
    (liste de ``SeriesInfo``), ``time_column``, ``time_is_datetime``,
    ``step_seconds`` (pas médian), ``n_duplicates`` (lignes au même horodatage
    qu'une autre) et ``notes`` (pertes et conversions faites à la lecture, aussi
    émises en ``TimeSeriesWarning``).

    Options de lecture :

    * ``doublons`` — lignes au même horodatage : ``"garder"`` (défaut) garde la
      première et avertit ; ``"cumuler"`` additionne les séries cumulées et
      moyenne les autres ; ``"refuser"`` lève ``TimeSeriesError`` ;
      ``"changement_heure"`` lit une heure locale de ``fuseau`` : la première
      des deux heures répétées en octobre est en heure d'été, la seconde en
      heure d'hiver, et l'index porte le fuseau (journée de 25 h). Tout autre
      doublon, une heure répétée absente du fichier ou une heure inexistante
      (mars) est alors refusé ;
    * ``fuseau`` — fuseau de ``"changement_heure"`` et des dates texte à
      décalages mélangés (instants conservés) ;
    * ``regle_methodes`` — ``"mots_entiers"`` (défaut) ou ``"historique"``.

    LIMITES : ``sum`` ignore les valeurs manquantes (voir ``n_missing``) ;
    ``mean`` n'est pas pondérée par la durée (voir ``time_mean``).
    """

    def __init__(self, data: pd.DataFrame, time_column: str, time_is_datetime: bool,
                 source: str = "", regle_methodes: str = "mots_entiers"):
        if regle_methodes not in METHOD_RULES:
            raise TimeSeriesError("Règle de méthode inconnue « %s » : %s"
                                  % (regle_methodes, ", ".join(METHOD_RULES)))
        self.regle_methodes = regle_methodes
        self.n_duplicates = 0
        self.notes: List[str] = []
        self.data = data
        self.time_column = time_column
        self.time_is_datetime = time_is_datetime
        self.source = source
        self.sheet = None               # feuille lue (classeur Excel)
        self.series: List[SeriesInfo] = []
        self._detect_series()

    # -- construction -------------------------------------------------------
    @classmethod
    def from_file(cls, path: str, sheet=None, time_column: Optional[str] = None,
                  sep: Optional[str] = None, decimal: Optional[str] = None,
                  encoding: Optional[str] = None, doublons: str = "garder",
                  fuseau: str = DEFAULT_TIMEZONE,
                  regle_methodes: str = "mots_entiers") -> "TimeSeriesTable":
        """Lit un fichier. ``sheet`` vide : la première feuille qui contient une colonne
        de temps et au moins une série (attribut ``sheet`` de la table rendue)."""
        def lire(feuille):
            table = cls.from_dataframe(
                _read_table(str(path), feuille, sep, decimal, encoding),
                time_column=time_column, source=str(path), doublons=doublons,
                fuseau=fuseau, regle_methodes=regle_methodes)
            table.sheet = feuille
            return table

        feuilles = sheet_names(str(path)) if sheet in (None, "") and os.path.isfile(str(path)) else []
        if not feuilles:
            return lire(sheet)
        premiere_erreur = None
        for feuille in feuilles:
            try:
                return lire(feuille)
            except TimeSeriesError as e:
                premiere_erreur = premiere_erreur or e
        raise premiere_erreur

    @classmethod
    def from_dataframe(cls, df: pd.DataFrame, time_column: Optional[str] = None,
                       source: str = "", doublons: str = "garder",
                       fuseau: str = DEFAULT_TIMEZONE,
                       regle_methodes: str = "mots_entiers") -> "TimeSeriesTable":
        if doublons not in DUPLICATE_POLICIES:
            raise TimeSeriesError("Traitement des doublons inconnu « %s » : %s"
                                  % (doublons, ", ".join(DUPLICATE_POLICIES)))
        notes: List[str] = []
        df = df.copy()
        df.columns = [str(c).strip() for c in df.columns]
        df = df.dropna(axis=1, how="all").dropna(axis=0, how="all")
        if df.empty:
            raise TimeSeriesError("Aucune donnée dans le fichier.")
        tcol, tvals, is_dt = cls._find_time(df, time_column, fuseau, notes)
        heure = None
        if is_dt and doublons != "cumuler" and tvals.has_duplicates and (
                tvals.dropna() == tvals.dropna().normalize()).all():
            # date et heure dans deux colonnes : on les réunit
            for c in df.columns:
                duree = _time_of_day(df[c]) if c != tcol else None
                if duree is not None:
                    tvals, heure = tvals + pd.TimedeltaIndex(duree), c
                    break
        out = pd.DataFrame(index=pd.Index(tvals, name=tcol))
        for c in df.columns:
            if c in (tcol, heure):
                continue
            num = _to_numeric(df[c])
            if num is not None:
                out[c] = num.to_numpy()
        valid_time = pd.notna(out.index)
        out = out[valid_time]
        if doublons == "changement_heure":
            out = cls._localize(out, is_dt, fuseau)
        out = out.sort_index(kind="stable")
        repeated = out.index.duplicated(keep="first")
        n_dup = int(repeated.sum())
        if n_dup:
            out = cls._merge_duplicates(out, repeated, doublons, tcol, regle_methodes, notes)
        if out.shape[1] == 0:
            raise TimeSeriesError("Aucune série numérique détectée (colonne de temps : « %s »)." % tcol)
        table = cls(out, tcol, is_dt, source, regle_methodes)
        table.n_duplicates = n_dup
        table.notes = notes
        for note in notes:
            warnings.warn(note, TimeSeriesWarning, stacklevel=2)
        return table

    @staticmethod
    def _localize(out: pd.DataFrame, is_dt: bool, timezone: str) -> pd.DataFrame:
        """Heure locale → index portant le fuseau. L'ordre du FICHIER distingue les
        deux passages de l'heure répétée ; rien n'est deviné quand il en manque un."""
        if not is_dt:
            raise TimeSeriesError("Changement d'heure : la colonne de temps n'est pas une date.")
        tz = _timezone(timezone)
        idx = out.index
        if idx.tz is not None:                  # décalage écrit : aucun instant ambigu
            return out.set_axis(idx.tz_convert(tz).rename(idx.name))
        if not len(idx):
            return out
        rank = pd.Series(1, index=range(len(idx))).groupby(idx.to_numpy()).cumsum().to_numpy()
        total = pd.Series(1, index=range(len(idx))).groupby(idx.to_numpy()).transform("sum").to_numpy()
        ascending = idx[-1] >= idx[0]
        summer = (rank == 1) if ascending else (rank == total)
        try:
            unsure = np.asarray(idx.tz_localize(tz, ambiguous="NaT", nonexistent="raise").isna())
            local = idx.tz_localize(tz, ambiguous=summer, nonexistent="raise")
        except Exception as e:
            raise TimeSeriesError("Heure inexistante en heure de %s (passage à l'heure "
                                  "d'été) : %s" % (timezone, e))
        alone = unsure & (total != 2)
        if alone.any():
            raise TimeSeriesError(
                "Changement d'heure : %s apparaît %d fois au lieu de 2 ; heure d'été ou "
                "d'hiver indéterminée." % (idx[alone][0], int(total[alone][0])))
        wrong = ~unsure & (total > 1)
        if wrong.any():
            raise TimeSeriesError("Doublon hors changement d'heure (%s) : %s apparaît %d fois."
                                  % (timezone, idx[wrong][0], int(total[wrong][0])))
        return out.set_axis(local.rename(idx.name))

    @staticmethod
    def _merge_duplicates(out, repeated, policy, tcol, rule, notes):
        """Lignes au même horodatage : gardée, cumulée ou refusée, jamais en silence."""
        n, first = int(repeated.sum()), out.index[repeated][0]
        what = "Colonne de temps « %s » : %d ligne(s) au même horodatage qu'une autre (1re : %s)" % (
            tcol, n, first)
        if policy in ("refuser", "changement_heure"):
            raise TimeSeriesError(what + ".")
        if policy == "garder":
            notes.append(what + ", IGNORÉE(S). Passage à l'heure d'hiver ou vrais doublons : "
                         "choisir doublons = « changement_heure », « cumuler » ou « refuser ».")
            return out[~repeated]
        find = _default_method if rule == "mots_entiers" else _default_method_historique
        grouped = out.groupby(level=0, sort=True)
        merged = pd.DataFrame({
            c: grouped[c].sum(min_count=1) if find(c)[0] == "sum"
            else grouped[c].last() if find(c)[0] == "last" else grouped[c].mean()
            for c in out.columns})
        merged.index.name = out.index.name
        notes.append(what + ", cumulée(s) : somme des séries cumulées, dernier relevé des "
                     "index, moyenne des autres.")
        return merged

    @staticmethod
    def _find_time(df: pd.DataFrame, forced: Optional[str],
                   timezone: str = DEFAULT_TIMEZONE, notes: Optional[List[str]] = None):
        cols = list(df.columns)
        if forced:
            if forced not in cols:
                raise TimeSeriesError("Colonne de temps « %s » absente. Colonnes : %s" % (forced, cols))
            cands = [forced]
        else:
            hinted = [c for c in cols if any(h in _strip_accents(c).lower() for h in _TIME_NAME_HINTS)]
            cands = hinted + [c for c in cols if c not in hinted]
        for c in cands:
            dt = _try_datetime(df[c], timezone, notes)
            if dt is not None:
                return c, pd.DatetimeIndex(dt), True
        # temps numérique (secondes, heures, indice) : nom évocateur ou 1re colonne croissante
        for c in cands:
            num = _to_numeric(df[c])
            if num is None or num.isna().any():
                continue
            hinted_name = any(h in _strip_accents(c).lower() for h in _TIME_NAME_HINTS)
            if (hinted_name or forced or c == cols[0]) and num.is_monotonic_increasing and num.nunique() > 1:
                return c, pd.Index(num.to_numpy(), dtype=float), False
        raise TimeSeriesError(
            "Colonne de temps introuvable. Précisez-la (time_column=...). Colonnes : %s" % cols)

    # -- détection ----------------------------------------------------------
    def _detect_series(self):
        self.series = []
        for c in self.data.columns:
            s = self.data[c]
            method, why = (_default_method if self.regle_methodes == "mots_entiers"
                           else _default_method_historique)(c)
            self.series.append(SeriesInfo(
                name=c, key=safe_name(c), n_valid=int(s.notna().sum()),
                n_missing=int(s.isna().sum()),
                minimum=float(s.min()) if s.notna().any() else None,
                maximum=float(s.max()) if s.notna().any() else None,
                mean=float(s.mean()) if s.notna().any() else None,
                default_method=method, reason=why))
        # clés uniques
        seen: Dict[str, int] = {}
        for si in self.series:
            n = seen.get(si.key, 0)
            seen[si.key] = n + 1
            if n:
                si.key = "%s_%d" % (si.key, n + 1)

    @property
    def names(self) -> List[str]:
        return [s.name for s in self.series]

    @property
    def step_seconds(self) -> Optional[float]:
        """Pas de temps médian des données brutes (s), None si < 2 points."""
        idx = self.data.index
        if len(idx) < 2:
            return None
        if self.time_is_datetime:
            d = np.diff(idx.values).astype("timedelta64[ns]").astype(float) / 1e9
        else:
            d = np.diff(idx.values.astype(float))
        return float(np.median(d))

    def describe(self) -> pd.DataFrame:
        """Tableau de la détection : une ligne par série."""
        return pd.DataFrame([{
            "serie": s.name, "cle": s.key, "valides": s.n_valid, "manquants": s.n_missing,
            "min": s.minimum, "max": s.maximum, "moyenne": s.mean,
            "methode_defaut": s.default_method, "raison": s.reason} for s in self.series])

    # -- agrégation ---------------------------------------------------------
    def _rules(self, methods, columns: Sequence[str]) -> Dict[str, List[str]]:
        """Normalise les règles : {série: [méthodes]} ; défaut = règle de détection."""
        rules: Dict[str, List[str]] = {}
        by_name = {s.name: s for s in self.series}
        if isinstance(methods, str):
            methods = {c: methods for c in columns}
        methods = dict(methods or {})
        for c in columns:
            m = methods.get(c, methods.get(by_name[c].key))
            if m is None or m == "auto":
                m = by_name[c].default_method
            lst = [m] if isinstance(m, str) else list(m)
            for one in lst:
                if one not in AGGREGATIONS:
                    raise TimeSeriesError("Méthode d'agrégation inconnue « %s » (série %s). Disponibles : %s"
                                          % (one, c, ", ".join(AGGREGATIONS)))
            rules[c] = lst
        return rules

    def fill(self, how: str = "interpolate", limit: Optional[int] = None) -> "TimeSeriesTable":
        """Rend une copie dont les trous sont comblés (none, ffill, bfill, interpolate, zero)."""
        if how not in FILL_METHODS:
            raise TimeSeriesError("Traitement des trous inconnu « %s » : %s" % (how, FILL_METHODS))
        d = self.data.copy()
        if how == "ffill":
            d = d.ffill(limit=limit)
        elif how == "bfill":
            d = d.bfill(limit=limit)
        elif how == "interpolate":
            d = d.interpolate(method="time" if self.time_is_datetime else "linear",
                              limit=limit, limit_area="inside")
        elif how == "zero":
            d = d.fillna(0.0)
        t = TimeSeriesTable(d, self.time_column, self.time_is_datetime, self.source,
                            self.regle_methodes)
        t.n_duplicates, t.notes, t.sheet = self.n_duplicates, list(self.notes), self.sheet
        return t

    def resample(self, freq: Union[str, float, None], methods=None,
                 columns: Optional[Iterable[str]] = None, fill: str = "none",
                 origin: str = "start", drop_empty: bool = True) -> pd.DataFrame:
        """Agrège les séries sur un pas ``freq`` et rend le DataFrame résultat.

        ``freq``     : texte pandas (« 15min », « 1h », « 1D », « MS »…) ou nombre de
                       secondes. ``None``/``""`` : pas d'agrégation (données brutes).
        ``methods``  : ``"mean"`` (pour toutes), ou ``{série: "sum" | ["mean","max"]}`` ;
                       ``"auto"``/absent = règle de détection (somme pour kWh, m³…,
                       moyenne sinon). Plusieurs méthodes → colonnes « série|méthode ».
        ``columns``  : sous-ensemble de séries (défaut : toutes).
        ``fill``     : traitement des trous AVANT agrégation (voir ``fill``).
        ``origin``   : « start » (bornes alignées sur le 1er point) ou « epoch »
                       (bornes calendaires : heures rondes, minuit…).
        Sans temps calendaire (secondes), ``freq`` doit être un nombre de secondes.
        """
        cols = list(columns) if columns is not None else self.names
        for c in cols:
            if c not in self.data.columns:
                raise TimeSeriesError("Série inconnue « %s ». Disponibles : %s" % (c, self.names))
        base = self.fill(fill).data[cols] if fill != "none" else self.data[cols]
        if freq in (None, "", 0):
            return base.copy()
        rules = self._rules(methods, cols)
        if self.time_is_datetime:
            rule = self._freq_text(freq)
            from pandas.tseries.frequencies import to_offset
            from pandas.tseries.offsets import Tick
            kw = {"origin": origin} if (isinstance(to_offset(rule), Tick)
                                        and origin in ("start", "epoch", "start_day")) else {}
            grouped = base.resample(rule, label="left", closed="left", **kw)
        else:
            secs = self._freq_seconds(freq)
            origin_t = float(base.index[0])
            bins = np.floor((base.index.values.astype(float) - origin_t) / secs) * secs + origin_t
            grouped = base.groupby(bins)
        out = pd.DataFrame(index=None)
        frames = {}
        for c, lst in rules.items():
            for m in lst:
                if m in TIME_WEIGHTED:
                    frames[c if len(lst) == 1 else "%s|%s" % (c, m)] =                         self._time_weighted(base[c], freq, m, origin)
                    continue
                if m in _PERCENTILES:
                    col = grouped[c].quantile(_PERCENTILES[m])
                    frames[c if len(lst) == 1 else "%s|%s" % (c, m)] = col
                    continue
                if m in MEAN_RATES:
                    somme = grouped[c].sum().where(grouped[c].count() > 0)
                    frames[c if len(lst) == 1 else "%s|%s" % (c, m)] = self._mean_rate(somme, freq, m)
                    continue
                col = grouped[c].agg(AGGREGATIONS[m])
                # somme d'un pas entièrement vide : NaN (et non 0) — un trou reste un trou
                if m == "sum":
                    cnt = grouped[c].count()
                    col = col.where(cnt > 0)
                frames[c if len(lst) == 1 else "%s|%s" % (c, m)] = col
        out = pd.DataFrame(frames)
        if drop_empty:
            out = out.dropna(how="all")
        out.index.name = self.time_column
        return out

    def _mean_rate(self, somme: pd.Series, freq, method: str) -> pd.Series:
        """Débit moyen d'une grandeur CUMULÉE sur le pas : somme du pas ÷ durée du pas.

        Un volume journalier de 240 m³ agrégé au pas « 1D » rend 10 m³/h (``rate_h``),
        0,1667 m³/min (``rate_min``) ou 0,002778 m³/s (``rate_s``). La durée est celle
        du pas ENTIER (24 h pour un jour, 28 à 31 jours pour un mois calendaire, 23 ou
        25 h le jour du changement d'heure en heure locale) : un pas que le fichier ne
        couvre qu'en partie (premier ou dernier jour incomplet) rend donc un débit
        sous-estimé, à lire avec le nombre de points du pas (méthode ``count``).
        Un pas sans aucun point reste vide (NaN), comme pour la somme.
        """
        unite = MEAN_RATES[method]
        if len(somme) == 0:
            return somme.astype(float)
        if self.time_is_datetime:
            from pandas.tseries.frequencies import to_offset
            off = to_offset(self._freq_text(freq))
            debut = pd.DatetimeIndex(somme.index)
            duree = np.asarray(((debut + off) - debut).total_seconds(), dtype=float)
        else:
            duree = np.full(len(somme), self._freq_seconds(freq))
        return somme.astype(float) / (duree / unite)

    def _time_weighted(self, serie: pd.Series, freq, method: str, origin: str) -> pd.Series:
        """Agrégation pondérée par la durée, CONVENTION PALIER (celle du rejeu et
        de la monotone) : la valeur du point i vaut sur [t_i, t_(i+1)[.

        Un palier qui chevauche une borne de pas est COUPÉ à la borne (la part
        de chaque pas est exacte, pas irréguliers compris) ; un pas sans point
        mais couvert par un palier reçoit la valeur tenue. Le dernier point tient
        jusqu'à la fin de son pas d'agrégation (jamais au-delà). Les valeurs
        manquantes ne pèsent rien (leur durée est retirée du dénominateur).

        ``time_mean``  : Σ v·d / Σ d ;
        ``integral_h`` : Σ v·d / 3600 (puissance kW -> énergie kWh) ;
        ``hours_on``   : Σ d sur v > 0, en heures.
        """
        s = serie.sort_index()
        if len(s) == 0:
            return pd.Series(dtype=float)
        if self.time_is_datetime:
            rule = self._freq_text(freq)
            from pandas.tseries.frequencies import to_offset
            from pandas.tseries.offsets import Tick
            off = to_offset(rule)
            if isinstance(off, Tick):
                if origin == "epoch":
                    start = s.index[0].floor(rule)
                else:
                    start = s.index[0]
                edges = pd.date_range(start, s.index[-1] + off, freq=rule)
            else:            # pas calendaire (mois…) : bornes calendaires
                edges = pd.date_range(s.index[0].normalize() - off, s.index[-1] + off, freq=rule)
                edges = edges[edges <= s.index[-1] + off]
                edges = edges[np.searchsorted(edges, s.index[0], side="right") - 1:]
            t = s.index.values.astype("datetime64[ns]").astype(np.int64) / 1e9
            e = edges.values.astype("datetime64[ns]").astype(np.int64) / 1e9
        else:
            secs = self._freq_seconds(freq)
            t = np.asarray(s.index, dtype=float)
            e = np.arange(t[0], t[-1] + secs, secs)
            if e[-1] <= t[-1]:
                e = np.append(e, e[-1] + secs)
            edges = e
        if np.any(np.diff(t) <= 0):
            raise TimeSeriesError("Temps non strictement croissant : pondération par la durée impossible.")
        v = s.values.astype(float)
        fin = e[np.searchsorted(e, t[-1], side="right")] if t[-1] < e[-1] else e[-1]
        bornes_palier = np.append(t[1:], fin)          # fin du palier de chaque point
        out = np.full(len(e) - 1, np.nan)
        for k in range(len(e) - 1):
            a, b = e[k], e[k + 1]
            d = np.clip(np.minimum(bornes_palier, b) - np.maximum(t, a), 0.0, None)
            ok = (d > 0) & np.isfinite(v)
            if not ok.any():
                continue
            if method == "time_mean":
                out[k] = float(np.sum(v[ok] * d[ok]) / np.sum(d[ok]))
            elif method == "integral_h":
                out[k] = float(np.sum(v[ok] * d[ok]) / 3600.0)
            else:
                out[k] = float(np.sum(d[ok & (v > 0)]) / 3600.0)
        return pd.Series(out, index=edges[:-1])

    @staticmethod
    def _freq_text(freq) -> str:
        if isinstance(freq, (int, float)):
            return "%gs" % float(freq)
        f = str(freq).strip()
        if re.fullmatch(r"\d+(\.\d+)?", f):
            return "%gs" % float(f)
        # alias français usuels
        f = re.sub(r"^(\d+),(\d+)", r"\1.\2", f)
        f = re.sub(r"(?i)^(\d+\.\d+)\s*(heures?|h|minutes?|mn|min|secondes?|sec|s|jours?|j)$",
                   lambda m: "%gs" % (float(m.group(1)) * {"h": 3600, "m": 60, "s": 1, "j": 86400}[
                       m.group(2)[0].lower()]), f)
        f = re.sub(r"(?i)^(\d*)\s*(secondes?|sec|s)$", lambda m: (m.group(1) or "1") + "s", f)
        f = re.sub(r"(?i)^(\d*)\s*(semaines?|sem)$", lambda m: (m.group(1) or "1") + "W", f)
        f = re.sub(r"(?i)^(\d*)\s*(ann[ée]es?|ans?)$", lambda m: (m.group(1) or "1") + "YS", f)
        f = re.sub(r"(?i)^(\d*)\s*(heures?|h)$", lambda m: (m.group(1) or "1") + "h", f)
        f = re.sub(r"(?i)^(\d*)\s*(jours?|j)$", lambda m: (m.group(1) or "1") + "D", f)
        f = re.sub(r"(?i)^(\d*)\s*(minutes?|mn|min)$", lambda m: (m.group(1) or "1") + "min", f)
        f = re.sub(r"(?i)^(\d*)\s*mois$", lambda m: (m.group(1) or "1") + "MS", f)
        return f

    @staticmethod
    def _freq_seconds(freq) -> float:
        if isinstance(freq, (int, float)):
            return float(freq)
        f = str(freq).strip().replace(",", ".")
        if re.fullmatch(r"\d+(\.\d+)?", f):
            return float(f)
        try:
            return float(pd.Timedelta(TimeSeriesTable._freq_text(f)).total_seconds())
        except Exception:
            raise TimeSeriesError("Pas « %s » illisible : donnez un nombre de secondes." % freq)

    # -- restitution --------------------------------------------------------
    @staticmethod
    def export(frame: pd.DataFrame, path: str, sep: str = ";", decimal: str = ",") -> str:
        """Écrit ``frame`` en .csv (séparateur « ; », décimale « , » par défaut : Excel FR)
        ou .xlsx selon l'extension. Rend le chemin."""
        ext = os.path.splitext(path)[1].lower()
        if ext in (".xlsx", ".xlsm"):
            if isinstance(frame.index, pd.DatetimeIndex) and frame.index.tz is not None:
                # Excel ne connaît pas les fuseaux : date en texte, décalage compris
                frame = frame.set_axis(pd.Index(frame.index.astype(str), name=frame.index.name))
            frame.to_excel(path)
        else:
            frame.to_csv(path, sep=sep, decimal=decimal)
        return path

    # -- monotone et tracés ---------------------------------------------------
    @staticmethod
    def step_durations_s(frame: pd.DataFrame) -> np.ndarray:
        """Durée (s) tenue par chaque ligne de ``frame`` : convention palier, la
        valeur du point ``i`` vaut sur [t_i, t_(i+1)[ (celle du rejeu pas à pas).
        Le dernier point reçoit le pas médian. Index calendaire ou en secondes."""
        idx = frame.index
        n = len(idx)
        if n == 0:
            return np.zeros(0)
        if n == 1:
            raise TimeSeriesError("Un seul point : sa durée n'est pas définie.")
        if isinstance(idx, pd.DatetimeIndex):
            t = idx.values.astype("datetime64[ns]").astype(np.int64) / 1e9
        else:
            t = np.asarray(idx, dtype=float)
        d = np.diff(t)
        if np.any(d <= 0):
            raise TimeSeriesError("Temps non strictement croissant : durées des pas indéfinies.")
        return np.append(d, np.median(d))

    @classmethod
    def duration_curve(cls, frame: pd.DataFrame,
                       columns: Optional[Iterable[str]] = None) -> Dict[str, pd.DataFrame]:
        """Monotone de chaque série : valeurs classées par ordre **décroissant**,
        chacune pondérée par la durée de son pas (un pas de 2 h compte double d'un
        pas d'1 h — un simple tri des valeurs serait faux sur un pas irrégulier).

        Rend ``{série: DataFrame}`` de colonnes ``duree_h`` (durée cumulée, fin du
        palier), ``fraction`` (part de la durée totale, 0-1) et ``valeur``. Les
        trous (NaN) sont exclus : leur durée ne compte pas."""
        cols = list(columns) if columns is not None else list(frame.columns)
        dt = cls.step_durations_s(frame)
        out = {}
        for c in cols:
            if c not in frame.columns:
                raise TimeSeriesError("Série inconnue « %s »." % c)
            v = frame[c].to_numpy(dtype=float)
            ok = ~np.isnan(v)
            if not ok.any():
                raise TimeSeriesError("Série « %s » : aucune valeur à classer." % c)
            order = np.argsort(-v[ok], kind="stable")
            vals, durs = v[ok][order], dt[ok][order]
            cum = np.cumsum(durs) / 3600.0
            out[c] = pd.DataFrame({"duree_h": cum, "fraction": cum / cum[-1], "valeur": vals})
        return out

    @staticmethod
    def _figure(n_axes: int, figure=None):
        """Figure matplotlib (sans pyplot : utilisable headless ou dans un canevas Qt)."""
        if figure is None:
            from matplotlib.figure import Figure
            figure = Figure(figsize=(9, max(3.0, 2.6 * n_axes)), tight_layout=True)
        figure.clear()
        axes = figure.subplots(n_axes, 1, sharex=True, squeeze=False)[:, 0]
        return figure, list(axes)

    @classmethod
    def plot_frame(cls, frame: pd.DataFrame, columns: Optional[Iterable[str]] = None,
                   separate: bool = False, figure=None, title: str = ""):
        """Trace les séries de ``frame`` en fonction du temps, en paliers (même
        convention que le rejeu). ``separate`` : un graphe par série (axes de
        temps partagés), utile quand les unités diffèrent. Rend la ``Figure``."""
        cols = list(columns) if columns is not None else list(frame.columns)
        if not cols:
            raise TimeSeriesError("Aucune série à tracer.")
        figure, axes = cls._figure(len(cols) if separate else 1, figure)
        for k, c in enumerate(cols):
            if c not in frame.columns:
                raise TimeSeriesError("Série inconnue « %s »." % c)
            ax = axes[k if separate else 0]
            ax.step(frame.index, frame[c].to_numpy(dtype=float), where="post", label=str(c))
            ax.grid(True, alpha=0.3)
            if separate:
                ax.set_ylabel(str(c))
        if not separate:
            axes[0].legend(loc="best", fontsize="small")
        axes[-1].set_xlabel(str(frame.index.name or "Temps")
                            + ("" if isinstance(frame.index, pd.DatetimeIndex) else " (s)"))
        if title:
            axes[0].set_title(title)
        return figure

    @classmethod
    def plot_duration_curve_frame(cls, frame: pd.DataFrame,
                                  columns: Optional[Iterable[str]] = None,
                                  separate: bool = False, figure=None, title: str = ""):
        """Trace la monotone (``duration_curve``) des séries de ``frame`` : valeur
        en fonction de la durée cumulée (h) pendant laquelle elle est atteinte ou
        dépassée. Rend la ``Figure``."""
        curves = cls.duration_curve(frame, columns)
        figure, axes = cls._figure(len(curves) if separate else 1, figure)
        for k, (c, d) in enumerate(curves.items()):
            ax = axes[k if separate else 0]
            # palier : la valeur i tient de duree_h[i-1] à duree_h[i]
            x = np.concatenate(([0.0], d["duree_h"].to_numpy()))
            y = np.concatenate((d["valeur"].to_numpy(), d["valeur"].to_numpy()[-1:]))
            ax.step(x, y, where="post", label=str(c))
            ax.grid(True, alpha=0.3)
            if separate:
                ax.set_ylabel(str(c))
        if not separate:
            axes[0].legend(loc="best", fontsize="small")
        axes[-1].set_xlabel("Durée cumulée (h) — valeur atteinte ou dépassée")
        axes[0].set_title(title or "Monotone")
        return figure

    def plot(self, columns: Optional[Iterable[str]] = None, freq=None, methods=None,
             fill: str = "none", origin: str = "start", separate: bool = False, figure=None):
        """Trace les séries choisies (agrégées si ``freq``, mêmes arguments que
        ``resample``). Rend la ``Figure``."""
        frame = self.resample(freq, methods, columns, fill, origin)
        return self.plot_frame(frame, separate=separate, figure=figure,
                               title=os.path.basename(self.source))

    def plot_duration_curve(self, columns: Optional[Iterable[str]] = None, freq=None,
                            methods=None, fill: str = "none", origin: str = "start",
                            separate: bool = False, figure=None):
        """Trace la monotone des séries choisies (agrégées si ``freq``). Rend la ``Figure``."""
        frame = self.resample(freq, methods, columns, fill, origin)
        return self.plot_duration_curve_frame(
            frame, separate=separate, figure=figure,
            title="Monotone — %s" % os.path.basename(self.source) if self.source else "")

    def rolling_sum(self, column: str, window, closed: str = "right") -> pd.Series:
        """Cumul glissant des ÉCHANTILLONS de ``column`` sur une fenêtre de temps
        ``window`` (« 24h », « 7D » ou un nombre de secondes) finissant à chaque
        point : Σ v_j pour t_i - window < t_j <= t_i (``closed="right"``).

        Pour une énergie relevée par pas (kWh), c'est la consommation des
        dernières ``window`` ; pour une puissance, intégrer d'abord
        (``resample(..., methods="integral_h")``). Les valeurs manquantes
        comptent zéro dans la somme mais ne créent aucun point."""
        if column not in self.data.columns:
            raise TimeSeriesError("Série inconnue « %s ». Disponibles : %s" % (column, self.names))
        s = self.data[column].sort_index()
        if self.time_is_datetime:
            return s.rolling(self._freq_text(window), closed=closed, min_periods=1).sum()
        secs = self._freq_seconds(window)
        t = np.asarray(s.index, dtype=float)
        c = np.concatenate(([0.0], np.cumsum(np.nan_to_num(s.values.astype(float)))))
        debut = np.searchsorted(t, t - secs, side="right")
        return pd.Series(c[1:] - c[debut], index=s.index, name=column)

    def player(self, freq=None, methods=None, columns=None, fill: str = "none",
               origin: str = "start") -> "TimeSeriesPlayer":
        """Rejoue les séries (agrégées si ``freq``) pas à pas."""
        frame = self.resample(freq, methods, columns, fill, origin)
        keys = {c: safe_name(c) for c in frame.columns}
        return TimeSeriesPlayer(frame, keys)


class TimeSeriesPlayer:
    """Séries prêtes à être rejouées : à l'indice ``i``, valeur de chaque série et
    instant simulé (secondes depuis le 1er point), pas de temps du pas ``i``.

    Les clés (``keys``) sont des identifiants sûrs : ce sont les noms d'attributs
    exposés au bus de signaux. Les valeurs manquantes restent ``nan`` : c'est au
    consommateur de décider (jamais de zéro silencieux).
    """

    def __init__(self, frame: pd.DataFrame, keys: Dict[str, str]):
        self.frame = frame
        self.columns = list(frame.columns)
        self.keys = dict(keys)
        n = len(frame)
        idx = frame.index
        if n and isinstance(idx, pd.DatetimeIndex):
            self.time_s = ((idx - idx[0]).total_seconds()).to_numpy(dtype=float)
            self.timestamps = list(idx)
        elif n:
            self.time_s = idx.to_numpy(dtype=float) - float(idx[0])
            self.timestamps = [float(x) for x in idx]
        else:
            self.time_s = np.zeros(0)
            self.timestamps = []
        if n > 1:
            d = np.diff(self.time_s)
            self.dt_s = np.append(d, d[-1])          # le dernier pas répète l'avant-dernier
        else:
            self.dt_s = np.array([0.0] * n)
        self._values = frame.to_numpy(dtype=float)

    def __len__(self):
        return len(self.frame)

    @property
    def n_steps(self) -> int:
        return len(self.frame)

    def values(self, i: int) -> Dict[str, float]:
        """{clé sûre: valeur} au pas ``i`` (indice borné à [0, n-1])."""
        if not len(self):
            return {}
        i = max(0, min(int(i), len(self) - 1))
        return {self.keys[c]: float(v) for c, v in zip(self.columns, self._values[i])}

    def at_time(self, t_s: float, interpolation: str = "step") -> Dict[str, float]:
        """Valeurs à l'instant ``t_s`` (secondes depuis le 1er point).

        ``interpolation`` (déclarée, jamais implicite) :
        * ``"step"`` (défaut, historique) : palier, valeur du pas dont
          l'intervalle [t_i, t_i+dt_i[ contient ``t_s`` ;
        * ``"linear"`` : interpolation linéaire entre t_i et t_(i+1) ; ``nan`` si
          l'un des deux voisins manque ; hors de [t_0, t_n-1], valeur du bord.
        """
        if not len(self):
            return {}
        if interpolation == "step":
            i = int(np.searchsorted(self.time_s, t_s, side="right") - 1)
            return self.values(i)
        if interpolation != "linear":
            raise TimeSeriesError("Interpolation « %s » inconnue : « step » ou « linear »."
                                  % interpolation)
        i = int(np.searchsorted(self.time_s, t_s, side="right") - 1)
        if i < 0 or i >= len(self) - 1:
            return self.values(i)
        t0, t1 = self.time_s[i], self.time_s[i + 1]
        w = (t_s - t0) / (t1 - t0)
        v = (1.0 - w) * self._values[i] + w * self._values[i + 1]
        return {self.keys[c]: float(x) for c, x in zip(self.columns, v)}

    def to_dict(self) -> Dict[str, List[float]]:
        return {self.keys[c]: self._values[:, k].tolist() for k, c in enumerate(self.columns)}
