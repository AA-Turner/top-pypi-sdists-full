# -*- coding: utf-8 -*-
"""Prix spot de l'électricité en France, heure par heure (VB70).

**Périmètre : zone de prix France**, enchère de la veille pour le lendemain
(EPEX Spot). Deux questions différentes, donc deux classes :

* ``DayAheadPrice`` : les 24 prix de DEMAIN, à partir des prix des jours passés et
  des prévisions de la veille (consommation, vent + solaire). Modèle LEAR ;
* ``AnnualHourlyPrice`` : les 8 760 prix d'une ANNÉE, à partir d'un scénario horaire
  (consommation, vent, solaire, nucléaire) et d'un niveau de prix DONNÉ, par mois ou
  pour l'année (marché à terme, budget). Aucun prix passé proche n'est utilisé.

Le niveau de prix n'a pas de valeur par défaut : il dépend du gaz et du CO2, que
le scénario physique ne contient pas. 276 EUR/MWh en moyenne en 2022, 58 en 2024.

DayAheadPrice : modèle LEAR
---------------------------
Lago et al. 2021 (`lago_2021`), éq. 2 p. 10 ; Koechlin et al. 2025
(`koechlin_2025`), éq. 6 p. 14. Une régression LASSO par heure de livraison, sur
les 24 prix de J-1, J-2, J-3 et J-7, les 24 valeurs de chaque prévision pour J, J-1
et J-7, et le type de jour (lundi, samedi, dimanche ou férié ; Koechlin p. 11).
Séries centrées sur la médiane, réduites par l'écart absolu médian, puis arc sinus
hyperbolique ; pénalité par le critère d'Akaike le long du chemin LARS ; fenêtre
glissante de 364 jours (Koechlin p. 16).

AnnualHourlyPrice : ordre de mérite appris
------------------------------------------
Construction PROPRE À CETTE LIBRAIRIE, aucun article ne la publie telle quelle.
Le rapport prix / prix moyen du mois est appris sur les années passées (arbres à
gradient, erreur absolue) en fonction de :

* la consommation résiduelle, consommation - vent - solaire ;
* la marge, consommation résiduelle - nucléaire disponible (moyenne sur 7 jours :
  le nucléaire module sur quelques heures PARCE QUE le prix est bas) ;
* l'heure légale, le jour de l'année, le type de jour.

Le prix est contraint à CROÎTRE avec les deux premières (ordre de mérite). Le
rapport prédit est multiplié par le niveau donné, dont la moyenne est respectée
exactement. Un arbre n'extrapole pas : ``out_of_range_share`` publie la part des
heures du scénario hors du domaine appris.

VALIDATION
----------
``DayAheadPrice`` : Koechlin 2025, **table 7 p. 25**, marché français, les 366 jours
de 2024. Erreur absolue moyenne 14,91 EUR/MWh pour 14,62 publié (+2 %), erreur
quadratique 19,75 pour 19,23, rapport à la naïve 0,686 pour 0,681. Naïve : 21,75 pour
21,48. Les prévisions de vent et de solaire de l'article viennent d'un fournisseur
privé, celles-ci d'Energy-Charts. Compter 10 s par jour prévu.

``AnnualHourlyPrice`` : AUCUNE référence publiée ; comparé aux prix réels, trois
années d'apprentissage, aucun prix horaire de la période prévue. EUR/MWh :

=====================================  ==========  ==========  ==============
erreur horaire moyenne (corrélation)   2024        2025        2026, 8 mois
=====================================  ==========  ==========  ==============
scénario réel, prix moyen du mois      18,2 (.82)  17,5 (.87)  22,8 (.86)
scénario réel, prix moyen de l'année   25,4 (.64)  24,4 (.72)  27,6 (.80)
année N-1 rejouée, moyenne du mois     25,9 (.62)  25,9 (.70)  33,1 (.72)
prix N-1 recopiés, moyenne du mois     26,7 (.60)  29,2 (.65)  36,7 (.69)
=====================================  ==========  ==========  ==============

Le niveau donné était la moyenne RÉELLE : l'erreur du marché à terme s'ajoute.
Les heures bon marché sont prévues en bon nombre (à 13 % près, scénario réel et
moyennes mensuelles) mais trop CHÈRES : sous 70 % du prix moyen, 27 EUR/MWh prévus
pour 14 réels en 2024, 20 pour 16 en 2025. Le gain d'une chaudière électrique calculé
avec ces prix est donc sous-estimé (VB78, mesuré ci-dessous).

Gain d'un équipement de 1 MW qui ne marche que sous un seuil, somme de (seuil − prix)
sur les heures sous le seuil, kEUR/MW ; scénario réel, prix moyen du mois donné,
apprentissage sur les trois années précédentes. ``distribution='quantiles'`` garde
l'ordre des heures donné par les arbres et remplace les rapports par les quantiles des
6 mois appris de prix moyen le plus proche (``quantile_months``) :

==========================  ==============  ==============  ==============
                            2024            2025            2026, 8 mois
==========================  ==============  ==============  ==============
réel, seuil 20 / 40         30,3 / 79,4     31,4 / 86,6     29,6 / 65,6
'median' (défaut)           5,1 / 37,3      20,5 / 64,5     20,1 / 46,5
'quantiles'                 10,8 / 45,9     27,9 / 76,6     14,3 / 38,9
erreur horaire, median      18,16           17,53           22,82
erreur horaire, quantiles   18,09           16,92           23,67
monotone, median            9,91            6,51            11,48
monotone, quantiles         7,85            3,18            11,85
==========================  ==============  ==============  ==============

Mieux en 2024 et 2025 sur tous les critères, MOINS BIEN en 2026 : ses mois d'été sont
chers (66 à 123 EUR/MWh, gaz) ET riches en heures négatives (solaire, 85 en juin),
alors que les mois appris de même niveau (été 2023) étaient peu dispersés. Le niveau
ne suffit pas à dire la dispersion : option, pas défaut. En 2024, aucun mois appris
(2021-2023) n'avait autant d'heures bon marché : sous-estimation persistante.

Tests : ``test/Facture/test_spot_price_fr.py``.

LIMITES
-------
* À un an, personne ne connaît le vent d'un mardi de novembre : le prix d'une heure
  PRÉCISE n'est pas prévisible. La forme des journées, la monotone et le nombre
  d'heures bon marché le sont, dans les limites mesurées ci-dessus.
* Les pointes de rareté (au-delà de quelques fois la moyenne du mois) sont sous-estimées.
* Pas de prix du gaz, du CO2, ni d'interconnexions : ils passent par le niveau.
* Depuis octobre 2025 l'enchère est au quart d'heure : moyenne horaire ici.

Données : ``load_public_data`` lit le jeu livré (2021 à août 2026) ; ``download_public_data``
va chercher des périodes plus récentes. Prix : Bundesnetzagentur | SMARD.de par
Energy-Charts, CC BY 4.0. Production et consommation : RTE, éCO2mix (ODRÉ),
Licence Ouverte 2.0. Prévisions de la veille : Energy-Charts.
"""
from __future__ import annotations

import os
from typing import Mapping, Optional, Union

import numpy as np
import pandas as pd

TZ = "Europe/Paris"
#: grandeurs du scénario annuel
FUNDAMENTALS = ("load_MW", "wind_MW", "solar_MW", "nuclear_MW")
#: prévisions de la veille utilisées par LEAR
FORECASTS = ("load_forecast_MW", "renewable_forecast_MW")
_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "spot_fr.csv.gz")


class SpotPriceError(ValueError):
    """Donnée absente, incomplète ou incohérente pour la prévision du prix spot."""


# ---------------------------------------------------------------------------
# Calendrier
# ---------------------------------------------------------------------------

def french_holidays(year: int) -> set:
    """Les onze jours fériés légaux de France métropolitaine (hors Alsace-Moselle)."""
    # dimanche de Pâques grégorien : algorithme de Meeus / Butcher
    a, (b, c) = year % 19, divmod(year, 100)
    (d, e), f = divmod(b, 4), (b + 8) // 25
    h = (19 * a + b - d - (b - f + 1) // 3 + 15) % 30
    i, k = divmod(c, 4)
    w = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * w) // 451
    month, day = divmod(h + w - 7 * m + 114, 31)
    easter = pd.Timestamp(year, month, day + 1)
    fixed = ((1, 1), (5, 1), (5, 8), (7, 14), (8, 15), (11, 1), (11, 11), (12, 25))
    return ({easter + pd.Timedelta(days=n) for n in (1, 39, 50)}
            | {pd.Timestamp(year, *md) for md in fixed})


def _is_holiday(days: pd.DatetimeIndex) -> np.ndarray:
    feries = set()
    for year in set(days.year):
        feries |= french_holidays(int(year))
    return days.isin(list(feries))


def _hourly(obj, name):
    """Série ou tableau horaire, indexé en heure légale française."""
    if not isinstance(obj.index, pd.DatetimeIndex) or obj.index.tz is None:
        raise SpotPriceError(
            "%s : index de dates AVEC fuseau horaire requis (sinon l'heure légale et "
            "les changements d'heure sont ambigus)" % name)
    if obj.index.has_duplicates:
        raise SpotPriceError("%s : dates en double" % name)
    utc = obj.sort_index().tz_convert("UTC")
    return utc.resample("1h").mean().tz_convert(TZ)


# ---------------------------------------------------------------------------
# Données publiques
# ---------------------------------------------------------------------------

def load_public_data() -> pd.DataFrame:
    """Jeu horaire livré : prix, fondamentaux réalisés et prévisions de la veille."""
    frame = pd.read_csv(_DATA, sep=";", index_col=0)
    frame.index = pd.to_datetime(frame.index, unit="s", utc=True).tz_convert(TZ)
    frame.index.name = None
    return frame


def download_public_data(start, end, timeout: float = 120.0,
                         pause_s: float = 15.0) -> pd.DataFrame:
    """Mêmes colonnes que ``load_public_data``, de ``start`` à ``end`` inclus (jours).

    Accès réseau : api.energy-charts.info (prix, prévisions) et
    odre.opendatasoft.com (éCO2mix). ``pause_s`` espace les appels à
    Energy-Charts, qui refuse les rafales (HTTP 429)."""
    import io
    import time

    import requests

    start, end = pd.Timestamp(start), pd.Timestamp(end)
    days = {"start": start.strftime("%Y-%m-%d"), "end": end.strftime("%Y-%m-%d")}

    def charts(path, key, **params):
        r = requests.get("https://api.energy-charts.info/" + path,
                         params=dict(params, **days), timeout=timeout)
        time.sleep(pause_s)
        if r.status_code == 404 or r.text.startswith("no content"):
            return None
        r.raise_for_status()
        d = r.json()
        s = pd.Series(d[key], dtype=float,
                      index=pd.to_datetime(d["unix_seconds"], unit="s", utc=True))
        return s[~s.index.duplicated()].resample("1h").mean()

    out = {"spot_EUR_MWh": charts("price", "price", bzn="FR")}
    prev = {t: charts("public_power_forecast", "forecast_values", country="fr",
                      production_type=t, forecast_type="day-ahead")
            for t in ("load", "solar", "wind_onshore", "wind_offshore")}
    out["load_forecast_MW"] = prev["load"]
    if prev["solar"] is not None and prev["wind_onshore"] is not None:
        res = prev["solar"] + prev["wind_onshore"]
        if prev["wind_offshore"] is not None:
            res = res.add(prev["wind_offshore"].reindex(res.index).fillna(0.0))
        out["renewable_forecast_MW"] = res
    borne = lambda j: j.tz_localize(TZ).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
    parts = []
    for jeu in ("eco2mix-national-cons-def", "eco2mix-national-tr"):
        r = requests.get(
            "https://odre.opendatasoft.com/api/explore/v2.1/catalog/datasets/%s/exports/csv" % jeu,
            params={"select": "date_heure,consommation,eolien,solaire,nucleaire",
                    "where": "date_heure>='%s' and date_heure<'%s'"
                             % (borne(start), borne(end + pd.Timedelta(days=1))),
                    "delimiter": ";"}, timeout=timeout)
        r.raise_for_status()
        if r.text.count("\n") > 1:
            parts.append(pd.read_csv(io.StringIO(r.content.decode("utf-8-sig")), sep=";"))
    if parts:
        e = pd.concat(parts)
        e.index = pd.to_datetime(e.pop("date_heure"), utc=True)
        e = e.apply(pd.to_numeric, errors="coerce").dropna(how="all")
        e = e[~e.index.duplicated()].sort_index().resample("1h").mean()
        for nom, col in zip(FUNDAMENTALS, ("consommation", "eolien", "solaire", "nucleaire")):
            out[nom] = e[col]
    out = {k: v for k, v in out.items() if v is not None}
    if not out:
        raise SpotPriceError("aucune donnée publiée du %(start)s au %(end)s" % days)
    frame = pd.concat(out, axis=1, sort=True)
    return frame.tz_convert(TZ)


def _scores(pred: pd.Series, obs: pd.Series) -> dict:
    both = pd.concat([pred, obs], axis=1, keys=("p", "o")).dropna()
    if both.empty:
        raise SpotPriceError("aucune heure commune entre la prévision et les prix observés")
    p, o = both["p"].to_numpy(), both["o"].to_numpy()
    r = float(np.corrcoef(p, o)[0, 1]) if p.std() > 0 and o.std() > 0 else float("nan")
    return {"hours": len(both), "MAE_EUR_MWh": float(np.abs(p - o).mean()),
            "RMSE_EUR_MWh": float(np.sqrt(((p - o) ** 2).mean())), "correlation": r,
            "duration_curve_MAE_EUR_MWh": float(np.abs(np.sort(p) - np.sort(o)).mean()),
            "negative_hours_predicted": int((p < 0).sum()),
            "negative_hours_observed": int((o < 0).sum())}


# ---------------------------------------------------------------------------
# Demain : LEAR
# ---------------------------------------------------------------------------

def _robust(a):
    """Médiane et écart absolu médian ramené à l'écart type d'une loi normale."""
    m = float(np.median(a))
    s = float(np.median(np.abs(a - m))) / 0.6745
    if not s > 0:
        raise SpotPriceError("série constante sur la fenêtre de calage")
    return m, s


class DayAheadPrice:
    """Les 24 prix spot d'un jour, prévus la veille (modèle LEAR, voir le module)."""

    LAGS_PRICE = (1, 2, 3, 7)
    LAGS_FORECAST = (0, 1, 7)

    INTERFACE = {
        'titre': 'Prévision du prix spot day-ahead France (J+1)',
        'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'spot_EUR_MWh', 'l': 'Prix spot horaires passés', 'u': 'EUR/MWh', 'defaut': None},
            {'k': 'load_forecast_MW', 'l': 'Prévision de consommation faite la veille', 'u': 'MW', 'defaut': None},
            {'k': 'renewable_forecast_MW', 'l': 'Prévision de production renouvelable faite la veille', 'u': 'MW', 'defaut': None},
            {'k': 'day', 'l': 'Jour à prévoir', 'u': '-', 'defaut': None},
            {'k': 'window_days', 'l': "Fenêtre d'apprentissage", 'u': 'j', 'defaut': 364},
            {'k': 'max_gap_h', 'l': 'Plus long trou comblé par interpolation', 'u': 'h', 'defaut': 48},
        ],
        'choix': [],
        'resultats': [
            {'k': 'price_EUR_MWh', 'l': 'Prix horaires prévus', 'u': 'EUR/MWh'},
            {'k': 'filled_hours', 'l': 'Heures comblées par interpolation', 'u': 'h'},
        ],
    }

    def __init__(self):
        #: prix horaires passés, au moins ``window_days`` + 7 jours avant ``day``
        self.spot_EUR_MWh: Optional[pd.Series] = None
        #: prévisions faites la veille, jour ``day`` COMPRIS
        self.load_forecast_MW: Optional[pd.Series] = None
        self.renewable_forecast_MW: Optional[pd.Series] = None
        #: jour à prévoir
        self.day = None
        self.window_days = 364
        #: trou le plus long comblé par interpolation (h) ; au-delà, refus
        self.max_gap_h = 48
        self.price_EUR_MWh: Optional[pd.Series] = None
        self.filled_hours = None
        self.df = None
        self._tables = None

    # -- tableaux jour x heure -------------------------------------------------
    def _prepare(self):
        series = [("spot_EUR_MWh", self.spot_EUR_MWh)] + [
            (n, getattr(self, n)) for n in FORECASTS]
        # clé sur le CONTENU, pas sur l'objet : une série modifiée sur place est relue
        key = tuple(None if s is None else
                    (id(s), len(s), int(pd.util.hash_pandas_object(s, index=True).sum()))
                    for _, s in series) + (self.max_gap_h,)
        if self._tables is not None and self._tables[0] == key:
            return self._tables[1]
        tables = {}
        self.filled_hours = {}
        for name, s in series:
            if s is None:
                raise SpotPriceError("%s : série horaire requise" % name)
            s = _hourly(s, name).astype(float)
            s = s.loc[s.first_valid_index():s.last_valid_index()]
            trou = s.isna()
            if trou.any():
                longueur = trou.groupby((~trou).cumsum()).sum().max()
                if longueur > self.max_gap_h:
                    raise SpotPriceError("%s : trou de %d h (max_gap_h = %d)"
                                         % (name, longueur, self.max_gap_h))
                s = s.interpolate()
            self.filled_hours[name] = int(trou.sum())
            t = pd.DataFrame({"v": s.to_numpy(), "h": s.index.hour,
                              "d": s.index.tz_localize(None).normalize()})
            t = t.pivot_table(index="d", columns="h", values="v", aggfunc="mean")
            # journées incomplètes écartées ; heure absente au passage à l'heure
            # d'été interpolée, heure double à l'heure d'hiver moyennée
            t = t[t.notna().sum(axis=1) >= 23].reindex(columns=range(24))
            tables[name] = t.interpolate(axis=1, limit_direction="both")
        self._tables = (key, tables)
        return tables

    def _forecast(self, day):
        from sklearn.linear_model import LassoLarsIC

        tables = self._prepare()
        w = int(self.window_days)
        days = pd.date_range(day - pd.Timedelta(days=w + 7), day, freq="D")
        price = tables["spot_EUR_MWh"].reindex(days[:-1])
        blocs = [("spot_EUR_MWh", price)] + [(n, tables[n].reindex(days)) for n in FORECASTS]
        for name, t in blocs:
            vide = t.index[t.isna().any(axis=1)]
            if len(vide):
                raise SpotPriceError("%s : %d jour(s) manquant(s) pour prévoir le %s, dont le %s"
                                     % (name, len(vide), day.date(), vide[0].date()))
        P = price.to_numpy()
        m, s = _robust(P[7:])
        Y = np.arcsinh((P - m) / s)
        cols = [Y[7 - k:w + 8 - k] for k in self.LAGS_PRICE]
        for name, t in blocs[1:]:
            x = t.to_numpy()
            mx, sx = _robust(x[7:-1])
            x = np.arcsinh((x - mx) / sx)
            cols += [x[7 - k:len(x) - k] for k in self.LAGS_FORECAST]
        j = days[7:]
        off = _is_holiday(j) | (j.dayofweek == 6)
        cols.append(np.c_[j.dayofweek == 0, (j.dayofweek == 5) & ~off, off].astype(float))
        F = np.hstack(cols)
        if w <= F.shape[1] + 1:
            raise SpotPriceError("window_days = %d : plus de %d jours requis (%d variables)"
                                 % (w, F.shape[1] + 1, F.shape[1]))
        mu, sd = F[:-1].mean(0), F[:-1].std(0)
        sd[sd == 0] = 1.0
        F = (F - mu) / sd
        gram = F[:-1].T @ F[:-1]
        out = np.empty(24)
        for h in range(24):
            reg = LassoLarsIC(criterion="aic", max_iter=2500, precompute=gram)
            out[h] = reg.fit(F[:-1], Y[7:, h]).predict(F[-1:])[0]
        return np.sinh(out) * s + m

    @staticmethod
    def _as_series(day, values):
        idx = pd.date_range(day, day + pd.Timedelta(days=1), freq="1h", tz=TZ, inclusive="left")
        return pd.Series(np.asarray(values)[idx.hour], index=idx, name="spot_EUR_MWh")

    def calculate(self):
        if self.day is None:
            raise SpotPriceError("day : jour à prévoir requis")
        day = pd.Timestamp(self.day).tz_localize(None).normalize()
        self.price_EUR_MWh = self._as_series(day, self._forecast(day))
        p = self.price_EUR_MWh
        self.df = pd.DataFrame({"DayAheadPrice": [
            str(day.date()), round(p.mean(), 2), round(p.min(), 2), p.idxmin().hour,
            round(p.max(), 2), p.idxmax().hour]},
            index=["Jour", "Prix moyen (EUR/MWh)", "Prix min (EUR/MWh)", "Heure du min",
                   "Prix max (EUR/MWh)", "Heure du max"])
        return self

    def naive(self, day) -> pd.Series:
        """Prévision naïve : J-7 les lundis, samedis et dimanches, J-1 sinon
        (Koechlin 2025, éq. 5 p. 12). C'est l'étalon à battre."""
        day = pd.Timestamp(day).tz_localize(None).normalize()
        ref = day - pd.Timedelta(days=7 if day.dayofweek in (0, 5, 6) else 1)
        t = self._prepare()["spot_EUR_MWh"]
        if ref not in t.index:
            raise SpotPriceError("spot_EUR_MWh : %s manquant" % ref.date())
        return self._as_series(day, t.loc[ref].to_numpy())

    def backtest(self, start, end, step_days: int = 1) -> dict:
        """Rejoue la prévision jour par jour et la compare au prix réel et à la
        prévision naïve (``rMAE`` < 1 : mieux que la naïve)."""
        jours = pd.date_range(start, end, freq="%dD" % step_days)
        if len(jours) == 0:
            raise SpotPriceError("backtest : aucun jour entre %s et %s (fin avant le début ?)"
                                 % (pd.Timestamp(start).date(), pd.Timestamp(end).date()))
        pred, ref = [], []
        for day in jours:
            pred.append(self._as_series(day, self._forecast(day)))
            ref.append(self.naive(day))
        obs = _hourly(self.spot_EUR_MWh, "spot_EUR_MWh")
        out = _scores(pd.concat(pred), obs)
        out["naive_MAE_EUR_MWh"] = _scores(pd.concat(ref), obs)["MAE_EUR_MWh"]
        out["rMAE"] = out["MAE_EUR_MWh"] / out["naive_MAE_EUR_MWh"]
        self.backtest_price_EUR_MWh = pd.concat(pred)
        return out


# ---------------------------------------------------------------------------
# Une année : ordre de mérite appris
# ---------------------------------------------------------------------------

def weather_year_scenario(history: pd.DataFrame, weather_year: int, target_year: int,
                          load_factor: float = 1.0, wind_factor: float = 1.0,
                          solar_factor: float = 1.0, nuclear_factor: float = 1.0) -> pd.DataFrame:
    """Scénario d'une année future : l'année ``weather_year`` rejouée.

    Décalage d'un nombre entier de semaines : un mardi reste un mardi. Les facteurs
    représentent l'évolution de la consommation et des parcs (1,2 sur le solaire =
    parc 20 % plus grand), appliquée à toutes les heures."""
    facteurs = {"load_factor": load_factor, "wind_factor": wind_factor,
                "solar_factor": solar_factor, "nuclear_factor": nuclear_factor}
    for nom, v in facteurs.items():
        if not (np.isfinite(v) and v >= 0):
            raise SpotPriceError("%s = %r : facteur positif ou nul requis (1 = inchangé)"
                                 % (nom, v))
    h = _hourly(history[list(FUNDAMENTALS)], "history")
    h.index = h.index.tz_localize(None)                       # heure légale
    h = h[~h.index.duplicated()]
    cible = pd.date_range("%d-01-01" % target_year, "%d-01-01" % (target_year + 1),
                          freq="1h", tz=TZ, inclusive="left")
    ecart = pd.Timestamp(target_year, 1, 1) - pd.Timestamp(weather_year, 1, 1)
    semaines = pd.Timedelta(weeks=round(ecart.days / 7))
    source = cible.tz_localize(None) - semaines
    out = h.reindex(source)
    manque = int(out.isna().any(axis=1).sum())
    if manque > 48:
        raise SpotPriceError("history : %d heures manquantes autour de %d"
                             % (manque, weather_year))
    out = out.interpolate(limit_direction="both")
    out.index = cible
    return out * [load_factor, wind_factor, solar_factor, nuclear_factor]


class AnnualHourlyPrice:
    """Prix spot de chaque heure d'une période longue (voir le module)."""

    FEATURES = ("margin_MW", "residual_MW", "hour", "day_of_year", "day_type")

    INTERFACE = {
        'titre': 'Prix spot horaire annuel France (scénario)',
        'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'history', 'l': 'Années passées (prix spot et fondamentaux)', 'u': '-', 'defaut': None},
            {'k': 'scenario', 'l': 'Période à prévoir (fondamentaux, pas horaire)', 'u': '-', 'defaut': None},
            {'k': 'price_level_EUR_MWh', 'l': 'Niveau de prix moyen (par mois ou global)', 'u': 'EUR/MWh', 'defaut': None},
            {'k': 'training_years', 'l': "Années d'apprentissage", 'u': 'an', 'defaut': 3},
            {'k': 'quantile_months', 'l': "Mois appris retenus (option 'quantiles')", 'u': '-', 'defaut': 6},
        ],
        'choix': [
            {'k': 'distribution', 'l': 'Distribution des prix horaires', 'options': ['median', 'quantiles'], 'defaut': 'median'},
        ],
        'resultats': [
            {'k': 'price_EUR_MWh', 'l': 'Prix horaires du scénario', 'u': 'EUR/MWh'},
            {'k': 'out_of_range_share', 'l': "Part des heures hors du domaine d'apprentissage", 'u': '-'},
            {'k': 'training_period', 'l': "Période d'apprentissage", 'u': '-'},
        ],
    }

    def __init__(self):
        #: années passées : ``spot_EUR_MWh`` + ``FUNDAMENTALS`` (None : jeu livré)
        self.history: Optional[pd.DataFrame] = None
        #: période à prévoir : ``FUNDAMENTALS``, pas horaire, sans prix
        self.scenario: Optional[pd.DataFrame] = None
        #: niveau moyen : {mois 1-12 ou 'AAAA-MM': EUR/MWh}, ou un nombre (période entière)
        self.price_level_EUR_MWh: Union[None, float, Mapping] = None
        #: années d'apprentissage avant le début du scénario
        self.training_years = 3
        #: 'median' (défaut) : rapport prédit par les arbres, distribution resserrée ;
        #: 'quantiles' : même ordre des heures, rapports remplacés par les quantiles
        #: des mois appris de niveau le plus proche (monotone restituée, VALIDATION)
        self.distribution = "median"
        #: nombre de mois appris retenus par l'option 'quantiles'
        self.quantile_months = 6
        self.price_EUR_MWh: Optional[pd.Series] = None
        self.out_of_range_share = None
        self.training_period = None
        self.df = None

    @staticmethod
    def _features(f, name):
        manque = [c for c in FUNDAMENTALS if c not in f.columns]
        if manque:
            raise SpotPriceError("%s : colonne(s) manquante(s) %s" % (name, ", ".join(manque)))
        residuel = f["load_MW"] - f["wind_MW"] - f["solar_MW"]
        nucleaire = f["nuclear_MW"].rolling(168, center=True, min_periods=1).mean()
        jours = f.index.tz_localize(None).normalize()
        return pd.DataFrame({
            "margin_MW": residuel - nucleaire, "residual_MW": residuel,
            "hour": f.index.hour, "day_of_year": f.index.dayofyear,
            "day_type": np.where(_is_holiday(jours), 6, f.index.dayofweek)}, index=f.index)

    def _levels(self, index):
        """Niveau de prix de chaque heure et groupe sur lequel sa moyenne est tenue."""
        niveau = self.price_level_EUR_MWh
        if niveau is None:
            raise SpotPriceError(
                "price_level_EUR_MWh requis : prix moyen par mois {1: ..., 12: ...} ou "
                "moyenne de la période (marché à terme, budget). Aucun défaut : il dépend "
                "du gaz et du CO2")
        if not isinstance(niveau, Mapping):
            groupe = np.zeros(len(index), dtype=int)
            valeurs = np.full(len(index), float(niveau))
        else:
            groupe = index.strftime("%Y-%m").to_numpy()
            table = {}
            for g in np.unique(groupe):
                v = niveau.get(g, niveau.get(int(g[5:])))
                if v is None:
                    raise SpotPriceError("price_level_EUR_MWh : mois %s manquant" % g)
                table[g] = float(v)
            valeurs = np.array([table[g] for g in groupe])
        if not np.all((valeurs > 0) & np.isfinite(valeurs)):
            raise SpotPriceError("price_level_EUR_MWh : niveaux finis et strictement positifs requis")
        return valeurs, groupe

    @staticmethod
    def _quantile_mapping(forme: pd.Series, appris: pd.Series, niveau_appris: pd.Series,
                          niveaux: np.ndarray, k: int) -> pd.Series:
        """Chaque mois du scénario : rang de chaque heure -> quantile des rapports
        prix / moyenne du mois des ``k`` mois appris dont le prix moyen est le plus
        proche du niveau donné. L'ordre des heures est celui des arbres ; seule la
        dispersion change (un mois à 30 EUR/MWh est plus dispersé, en rapport, qu'un
        mois à 200)."""
        k = int(k)
        mois_appris = appris.index.strftime("%Y-%m").to_numpy()
        niveau_mois = niveau_appris.groupby(mois_appris).first()
        if not 1 <= k <= len(niveau_mois):
            raise SpotPriceError("quantile_months = %d : entre 1 et %d (mois appris)"
                                 % (k, len(niveau_mois)))
        out = pd.Series(np.nan, index=forme.index)
        mois = forme.index.strftime("%Y-%m").to_numpy()
        for m in np.unique(mois):
            sel = mois == m
            proches = (niveau_mois - niveaux[sel].mean()).abs().nsmallest(k).index
            ref = appris.to_numpy()[np.isin(mois_appris, proches)]
            rang = forme[sel].rank(method="average").to_numpy()
            out[sel] = np.quantile(ref, (rang - 0.5) / sel.sum())
        return out

    def calculate(self):
        from sklearn.ensemble import HistGradientBoostingRegressor

        # Un refus ne laisse pas les prix du calcul précédent.
        self.price_EUR_MWh = self.out_of_range_share = self.training_period = self.df = None
        if self.distribution not in ("median", "quantiles"):
            raise SpotPriceError("distribution = %r : 'median' ou 'quantiles'"
                                 % (self.distribution,))
        if self.scenario is None:
            raise SpotPriceError("scenario requis (voir weather_year_scenario)")
        scenario = _hourly(self.scenario, "scenario")
        if scenario.empty or scenario.reindex(columns=list(FUNDAMENTALS)).isna().any().any():
            raise SpotPriceError("scenario : valeurs manquantes dans %s" % ", ".join(FUNDAMENTALS))
        niveaux, groupe = self._levels(scenario.index)

        history = _hourly(load_public_data() if self.history is None else self.history, "history")
        if "spot_EUR_MWh" not in history.columns:
            raise SpotPriceError("history : colonne spot_EUR_MWh manquante")
        # jamais un prix de la période prévue ni postérieur
        fin = scenario.index[0]
        connu = history[history.index < fin].dropna(subset=["spot_EUR_MWh", *FUNDAMENTALS])
        if connu.empty:
            raise SpotPriceError("history : aucune donnée avant le %s" % fin.date())
        debut = connu.index[-1] - pd.DateOffset(years=int(self.training_years))
        connu = connu[connu.index > debut]
        if len(connu) < 8000:
            raise SpotPriceError("history : %d h exploitables avant le %s, une année au moins "
                                 "est requise" % (len(connu), fin.date()))
        mois = connu.index.strftime("%Y-%m")
        moyenne = connu.groupby(mois)["spot_EUR_MWh"].transform("mean")
        if not (moyenne > 0).all():
            raise SpotPriceError("history : prix moyen mensuel nul ou négatif")
        X, Xs = self._features(connu, "history"), self._features(scenario, "scenario")
        reg = HistGradientBoostingRegressor(
            loss="absolute_error", max_iter=300, learning_rate=0.05, min_samples_leaf=40,
            monotonic_cst=[1, 1, 0, 0, 0], random_state=0)
        reg.fit(X.to_numpy(dtype=float), (connu["spot_EUR_MWh"] / moyenne).to_numpy())
        forme = pd.Series(reg.predict(Xs.to_numpy(dtype=float)), index=scenario.index)
        if self.distribution == "quantiles":
            forme = self._quantile_mapping(forme, connu["spot_EUR_MWh"] / moyenne, moyenne,
                                           niveaux, self.quantile_months)
        base = forme.groupby(groupe).transform("mean")
        if not (base > 0).all():
            raise SpotPriceError("forme prédite de moyenne nulle ou négative : scénario "
                                 "trop éloigné des années apprises")
        self.price_EUR_MWh = (forme / base * niveaux).rename("spot_EUR_MWh")
        dehors = np.zeros(len(Xs), dtype=bool)
        for c in ("margin_MW", "residual_MW"):
            dehors |= ((Xs[c] < X[c].min()) | (Xs[c] > X[c].max())).to_numpy()
        self.out_of_range_share = float(dehors.mean())
        self.training_period = (connu.index[0], connu.index[-1])
        p = self.price_EUR_MWh
        self.df = pd.DataFrame({"AnnualHourlyPrice": [
            str(p.index[0].date()), str(p.index[-1].date()), len(p), round(p.mean(), 2),
            round(p.quantile(0.1), 2), round(p.quantile(0.9), 2), int((p < 0).sum()),
            round(100 * self.out_of_range_share, 2),
            "%s - %s" % tuple(d.date() for d in self.training_period)]},
            index=["Début", "Fin", "Heures", "Prix moyen (EUR/MWh)", "Décile bas (EUR/MWh)",
                   "Décile haut (EUR/MWh)", "Heures à prix négatif",
                   "Heures hors domaine appris (%)", "Apprentissage"])
        return self

    def evaluate(self, observed: pd.Series) -> dict:
        """Écarts à des prix observés : erreur horaire, corrélation, monotone."""
        if self.price_EUR_MWh is None:
            raise SpotPriceError("calculate() d'abord")
        return _scores(self.price_EUR_MWh, _hourly(observed, "observed"))
