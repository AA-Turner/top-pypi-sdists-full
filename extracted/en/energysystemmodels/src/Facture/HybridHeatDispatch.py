# -*- coding: utf-8 -*-
"""Appoint électrique d'une chaufferie gaz : dispatch horaire et puissance souscrite.

**Périmètre : France uniquement.** Tout le calcul économique est français : part
variable et part puissance du **TURPE** (grilles CRE, ``Facture.TURPE``), plages
temporelles TURPE (P, HPH, HCH, HPE, HCE), **accise** française sur l'électricité,
prix spot de la zone France et réserves de **RTE** (aFRR à la hausse et à la
baisse). Il ne s'applique pas tel quel ailleurs : en Algérie par exemple
(Sonalgaz), ni grille TURPE ni marché de réserves ouvert aux consommateurs.
``country`` vaut « France » et toute autre valeur est refusée
(``DispatchError``). La chaudière électrique elle-même
(``ThermodynamicCycles.ElectricBoiler``) est générique.

Question traitée : une chaudière électrique (ou une PAC) installée **à côté** d'une
chaudière gaz prend-elle la chaleur aux heures où l'électricité coûte moins que le
gaz, et combien cela rapporte-t-il par an, réserves de RTE comprises, une fois payée
la puissance souscrite supplémentaire ?

Entrées (séries alignées sur un même index temporel) :

* ``load_kW`` : courbe de charge du **besoin thermique utile** servi aujourd'hui par
  le gaz (kW utiles, pas quelconque : horaire, quart-horaire, irrégulier) ;
* ``spot_EUR_MWh`` : prix spot de l'électricité ;
* ``periods`` : plage TURPE de chaque pas (« P », « HPH », « HCH », « HPE »,
  « HCE ») — fixée par le gestionnaire de réseau pour le point de livraison, donc
  **donnée** ; ``classify_periods`` la construit à partir des heures du contrat ;
* facultatif, prix de capacité aFRR ``afrr_up_EUR_MW_h`` / ``afrr_down_EUR_MW_h``.

Coûts **marginaux** seulement (ce qui varie avec le MWh déplacé) :

* gaz : ``gas_marginal_EUR_MWh_PCS`` (molécule + ATRD variable + accise) divisé par
  le rendement PCS de la chaudière gaz, plus le CO₂ si le site paie le quota ;
* électricité : spot + part variable TURPE de la plage + accise, divisé par le
  rendement (ou COP) de l'appoint.

Décision à chaque pas, **à chaleur livrée inchangée** (le gaz reprend tout ce que
l'appoint ne fait pas ; sa capacité est supposée suffisante). Sans stockage, le gain
d'un pas est linéaire en la puissance de l'appoint : l'optimum est donc à une borne,
« appoint à fond » (min(charge, P_max × rendement)) ou « appoint arrêté ». On compare :

* en marche : marge énergie + capacité aFRR **à la hausse** (l'appoint peut s'arrêter,
  le gaz reprend) = P_élec ;
* à l'arrêt : capacité aFRR **à la baisse** (l'appoint peut démarrer, le gaz recule)
  = la même puissance.

Puissance souscrite : la part puissance TURPE est une somme télescopique sur les
plages rangées P ≤ HPH ≤ HCH ≤ HPE ≤ HCE. Ajouter ``P_max_kW`` sur les *k* dernières
plages donne six options (aucune, HCE, HPE+HCE, à partir de HCH, à partir de HPH,
partout). L'appoint ne tourne et n'offre de réserve que dans les plages souscrites :
il ne peut donc **pas** provoquer de dépassement, à condition que le site reste sous
sa souscription d'origine (hypothèse déclarée, non vérifiée faute de courbe du site).
L'option retenue maximise le gain net = économie d'énergie + revenus de capacité −
surcoût de part puissance (proratisé sur la durée des données).

Non compté, et dit : l'**énergie activée** des réserves (rémunération et coût de la
bascule), les pénalités de dépassement d'un site déjà au-dessus de sa souscription,
le stockage de chaleur. Aucun facteur d'émission par défaut : le CO₂ n'est calculé
que si les deux facteurs sont fournis.
"""
from __future__ import annotations

import contextlib
import io
from datetime import date as _date
from typing import Dict, Iterable, Optional, Sequence, Union

import numpy as np
import pandas as pd

#: seul pays couvert : TURPE (CRE), accise française, réserves de RTE
COUNTRY = "France"
#: plages TURPE dans l'ordre de la somme télescopique (puissance souscrite croissante)
PERIODS = ("P", "HPH", "HCH", "HPE", "HCE")
#: nom des champs de ``Facture.TURPE`` (HPE/HCE = « basse saison » HPB/HCB)
_TURPE_NAME = {"P": "pointe", "HPH": "HPH", "HCH": "HCH", "HPE": "HPB", "HCE": "HCB"}
#: libellés des options de souscription (k dernières plages)
OPTION_LABELS = {0: "aucune", 1: "HCE", 2: "HPE+HCE", 3: "à partir de HCH",
                 4: "à partir de HPH", 5: "toutes les plages"}


class DispatchError(ValueError):
    """Donnée manquante ou incohérente pour l'optimisation du dispatch."""


# ---------------------------------------------------------------------------
# Plages TURPE et coûts tirés de Facture.TURPE (pas de barème recopié ici)
# ---------------------------------------------------------------------------

def classify_periods(index, winter_months: Iterable[int], off_peak_hours: Iterable[int],
                     peak_months: Iterable[int] = (), peak_hours: Iterable[int] = (),
                     weekend_off_peak: Union[bool, str] = None,
                     summer_off_peak_hours: Optional[Iterable[int]] = None) -> pd.Series:
    """Plage TURPE de chaque instant de ``index`` (DatetimeIndex).

    Tous les paramètres viennent du **contrat** (heures creuses fixées par le
    gestionnaire de réseau) : aucun n'a de défaut physique, d'où l'obligation de
    les donner. ``off_peak_hours`` : heures (0-23) creuses ; ``peak_months`` et
    ``peak_hours`` : la pointe ; ``summer_off_peak_hours`` : heures creuses des mois
    hors ``winter_months`` quand elles diffèrent de l'hiver (``None`` = les mêmes).

    ``weekend_off_peak`` :

    * ``"dimanche"`` : règle **HTA** ; dimanche entier en heures creuses, pointe du
      lundi au samedi ;
    * ``True`` : règle **HTB** ; samedi et dimanche entiers en heures creuses, pointe
      du lundi au vendredi ;
    * ``False`` : heures creuses identiques tous les jours, pointe du lundi au vendredi.

    SOURCE : CRE, délibération 2025-78 du 13 mars 2025, p. 117 (tableau 46, HTB et
    HTA), p. 119 (tableau 47 : en saison basse, heures creuses à favoriser de 2 h à
    6 h et de 11 h à 17 h) et p. 152 (HTA : dimanches entièrement en heures creuses,
    8 heures creuses les autres jours).

    LIMITES : les jours fériés, creux en HTB, ne sont pas distingués ; le nombre
    d'heures creuses par jour n'est pas contrôlé."""
    if weekend_off_peak is None:
        raise DispatchError("classify_periods : préciser weekend_off_peak (True/False), "
                            "c'est une clause du contrat.")
    if isinstance(weekend_off_peak, str) and weekend_off_peak != "dimanche":
        raise DispatchError("classify_periods : weekend_off_peak = %r, attendu True, False ou "
                            "'dimanche'." % weekend_off_peak)
    dimanche_seul = isinstance(weekend_off_peak, str)
    idx = pd.DatetimeIndex(index)
    winter = set(int(m) for m in winter_months)
    hc = set(int(h) for h in off_peak_hours)
    hc_ete = hc if summer_off_peak_hours is None else set(int(h) for h in summer_off_peak_hours)
    pm, ph = set(int(m) for m in peak_months), set(int(h) for h in peak_hours)
    out = []
    for t in idx:
        weekend = t.dayofweek >= (6 if dimanche_seul else 5)
        if pm and t.month in pm and t.hour in ph and not weekend:
            out.append("P")
            continue
        creuse = t.hour in (hc if t.month in winter else hc_ete) or (weekend and weekend_off_peak)
        if t.month in winter:
            out.append("HCH" if creuse else "HPH")
        else:
            out.append("HCE" if creuse else "HPE")
    return pd.Series(out, index=idx, name="period")


def _turpe(domaine_tension, version_utilisation, ps_by_period, tariff_date):
    from Facture.TURPE import TurpeCalculator, input_Contrat, input_Facture, input_Tarif
    d = pd.Timestamp(tariff_date)
    start = _date(d.year, d.month, 1)
    end = (pd.Timestamp(start) + pd.offsets.MonthEnd(0)).date()
    contrat = input_Contrat(domaine_tension=domaine_tension, version_utilisation=version_utilisation,
                            **{"PS_" + _TURPE_NAME[p]: float(ps_by_period[p]) for p in PERIODS})
    fac = input_Facture(start=str(start), end=str(end),
                        **{"kWh_" + _TURPE_NAME[p]: 1000.0 for p in PERIODS})
    # seul le TURPE est lu : accise nulle saisie (le défaut de grille est refusé depuis TURPE 7)
    calc = TurpeCalculator(contrat, input_Tarif(c_euro_kwh_CSPE_TICFE=0.0), fac)
    with contextlib.redirect_stdout(io.StringIO()):
        calc.calculate_turpe(hausse_PS_kW=None)
    return calc


def turpe_variable_EUR_MWh(domaine_tension: str, version_utilisation: str,
                           tariff_date, ps_by_period: Optional[Dict[str, float]] = None
                           ) -> Dict[str, float]:
    """Part variable de soutirage TURPE (€/MWh) de chaque plage, lue dans la grille
    en vigueur à ``tariff_date`` par ``Facture.TURPE.TurpeCalculator``."""
    ps = ps_by_period or {p: 100.0 for p in PERIODS}
    calc = _turpe(domaine_tension, version_utilisation, ps, tariff_date)
    return {p: float(getattr(calc, "euro_CS_variable_" + _TURPE_NAME[p])) for p in PERIODS}


def subscribed_power_cost_EUR_per_year(domaine_tension: str, version_utilisation: str,
                                       tariff_date, ps_by_period: Dict[str, float]) -> float:
    """Composante de soutirage fixe annuelle (€/an) d'un profil de puissances
    souscrites, par ``Facture.TURPE.TurpeCalculator`` (somme télescopique)."""
    _check_ps(ps_by_period)
    return float(_turpe(domaine_tension, version_utilisation, ps_by_period,
                        tariff_date).euro_an_CS_fixe)


def _check_ps(ps):
    missing = [p for p in PERIODS if p not in ps]
    if missing:
        raise DispatchError("Puissance souscrite manquante pour %s." % ", ".join(missing))
    vals = [float(ps[p]) for p in PERIODS]
    if any(b < a - 1e-9 for a, b in zip(vals, vals[1:])):
        raise DispatchError("Puissances souscrites non croissantes (P ≤ HPH ≤ HCH ≤ HPE ≤ HCE "
                            "exigé par le TURPE) : %s." % dict(zip(PERIODS, vals)))


# ---------------------------------------------------------------------------
# Optimiseur
# ---------------------------------------------------------------------------

class Object:
    """Dispatch gaz / électricité / réserve et choix de la puissance souscrite.

    Après ``calculate()`` : ``options`` (une ligne par option de souscription),
    ``timeseries`` (pas à pas de l'option retenue) et les grandeurs scalaires
    ``spot_breakeven_EUR_MWh`` (moyenne pondérée), ``elec_share_pct``,
    ``MWh_switched``, ``savings_EUR``, ``CO2_avoided_t``, ``afrr_up_MW_mean``,
    ``afrr_down_MW_mean``, ``afrr_revenue_EUR``, ``subscribed_power_cost_EUR``,
    ``net_gain_EUR``, ``net_gain_EUR_per_year``, ``payback_years``,
    ``best_option``, ``subscribed_kW_by_period``."""

    INTERFACE = {'titre': 'Chaudière hybride gaz / électricité : arbitrage et réserve aFRR', 'entrees': [], 'sorties': [], 'parametres': [{'k': 'load_kW', 'l': 'Besoin de chaleur (série)', 'u': 'kW', 'defaut': None}, {'k': 'spot_EUR_MWh', 'l': 'Prix spot électricité (série)', 'u': '€/MWh', 'defaut': None}, {'k': 'P_max_kW', 'l': "Puissance max de l'appoint électrique", 'u': 'kW', 'defaut': None}, {'k': 'P_min_kW', 'l': "Puissance min de l'appoint électrique", 'u': 'kW', 'defaut': 0.0}, {'k': 'efficiency', 'l': "Rendement (chaudière) ou COP (PAC) de l'appoint électrique", 'u': '', 'defaut': None}, {'k': 'gas_marginal_EUR_MWh_PCS', 'l': 'Coût marginal du gaz', 'u': '€/MWh PCS', 'defaut': None}, {'k': 'gas_efficiency_PCS', 'l': 'Rendement gaz sur PCS', 'u': '', 'defaut': None}, {'k': 'co2_price_EUR_t', 'l': 'Prix du CO2', 'u': '€/t', 'defaut': 0.0}, {'k': 'excise_EUR_MWh', 'l': "Accise sur l'électricité", 'u': '€/MWh', 'defaut': None}, {'k': 'connection_cost_EUR', 'l': 'Coût de raccordement', 'u': '€', 'defaut': None}], 'choix': [], 'resultats': [{'k': 'best_option', 'l': 'Option retenue', 'u': ''}, {'k': 'elec_share_pct', 'l': 'Part électrique', 'u': '%'}, {'k': 'MWh_switched', 'l': "Énergie basculée sur l'électricité", 'u': 'MWh'}, {'k': 'savings_EUR', 'l': 'Économie', 'u': '€'}, {'k': 'afrr_revenue_EUR', 'l': 'Revenu de réserve aFRR', 'u': '€'}, {'k': 'net_gain_EUR_per_year', 'l': 'Gain net annuel', 'u': '€/an'}, {'k': 'CO2_avoided_t', 'l': 'CO2 évité', 'u': 't'}, {'k': 'payback_years', 'l': 'Temps de retour', 'u': 'an'}]}

    def __init__(self):
        self.country = COUNTRY              # France uniquement (TURPE, accise, RTE)
        # séries
        self.load_kW = None
        self.spot_EUR_MWh = None
        self.periods = None
        self.afrr_up_EUR_MW_h = None
        self.afrr_down_EUR_MW_h = None
        # appoint électrique (données constructeur, sans défaut)
        self.P_max_kW = None
        self.efficiency = None              # chaudière : rendement ; PAC : COP
        self.P_min_kW = 0.0
        self.response_time_s = None
        # produit de réserve : temps de réponse exigé (s), à saisir si prix aFRR
        self.reserve_max_response_time_s = None
        # gaz
        self.gas_marginal_EUR_MWh_PCS = None
        # sinon lu dans une facture gaz Facture.EnergyBill de famille « ATR_gaz »
        # (molécule + terme proportionnel ATRD + accise, calculés par
        # Facture.ATR_Transport_Distribution) ; la valeur saisie l'emporte
        self.gas_bill = None
        self.gas_efficiency_PCS = None
        # CO2 (facultatif)
        self.co2_price_EUR_t = 0.0
        self.co2_gas_t_per_MWh_PCS = None
        self.co2_elec_t_per_MWh = None
        # électricité
        self.turpe_variable = None          # {plage: €/MWh} ; sinon lu dans la grille
        self.excise_EUR_MWh = None
        self.domaine_tension = None
        self.version_utilisation = None
        self.tariff_date = None
        self.base_subscribed_kW = None      # {plage: kW} souscription actuelle
        self.subscription_options = None    # liste d'ensembles de plages ; défaut : k dernières
        self.connection_cost_EUR = None     # PTF Enedis + poste client (facultatif)
        # sorties
        self.options = None
        self.timeseries = None

    # -- préparation --------------------------------------------------------
    def _frame(self):
        if self.load_kW is None or self.spot_EUR_MWh is None or self.periods is None:
            raise DispatchError("Dispatch : load_kW, spot_EUR_MWh et periods sont obligatoires.")
        f = pd.DataFrame({"load_kW": pd.Series(self.load_kW, dtype=float),
                          "spot": pd.Series(self.spot_EUR_MWh, dtype=float),
                          "period": pd.Series(self.periods).astype(str)})
        for name, s in (("afrr_up", self.afrr_up_EUR_MW_h), ("afrr_down", self.afrr_down_EUR_MW_h)):
            f[name] = 0.0 if s is None else pd.Series(s, dtype=float)
        if len(f) < 2:
            raise DispatchError("Dispatch : au moins deux pas de temps.")
        bad = f[["load_kW", "spot", "afrr_up", "afrr_down"]].isna().any(axis=1)
        if bad.any():
            raise DispatchError("Dispatch : %d pas sans valeur (charge, spot ou aFRR) ; combler les "
                                "trous avant (ex. TimeSeriesTable.fill)." % int(bad.sum()))
        unknown = sorted(set(f["period"]) - set(PERIODS))
        if unknown:
            raise DispatchError("Dispatch : plages inconnues %s (attendu %s)." % (unknown, PERIODS))
        if (f["load_kW"] < 0).any():
            raise DispatchError("Dispatch : charge thermique négative.")
        from ThermodynamicCycles.Signals.TimeSeries import TimeSeriesTable
        f["dt_h"] = TimeSeriesTable.step_durations_s(f) / 3600.0
        return f

    def _check(self):
        if str(self.country).strip().lower() != COUNTRY.lower():
            raise DispatchError(
                "Dispatch : calcul France uniquement (TURPE, accise, réserves de RTE) ; "
                "pays %r non couvert." % self.country)
        from ThermodynamicCycles.recalcul import oublier, publier
        oublier(self)           # prix lu sur la facture au tour precedent (VB61)
        if self.gas_marginal_EUR_MWh_PCS is None and self.gas_bill is not None:
            publier(self, 'gas_marginal_EUR_MWh_PCS', self._gas_marginal_from_bill())
        for name in ("P_max_kW", "efficiency", "gas_marginal_EUR_MWh_PCS",
                     "gas_efficiency_PCS", "excise_EUR_MWh", "base_subscribed_kW"):
            if getattr(self, name) is None:
                raise DispatchError("Dispatch : %s obligatoire." % name)
        if self.P_max_kW <= 0 or self.efficiency <= 0 or not 0 < self.gas_efficiency_PCS <= 1.2:
            raise DispatchError("Dispatch : P_max_kW > 0, efficiency > 0, 0 < rendement gaz PCS "
                                "attendus.")
        if self.co2_price_EUR_t and self.co2_gas_t_per_MWh_PCS is None:
            raise DispatchError("Dispatch : prix du CO2 sans facteur d'émission du gaz.")
        _check_ps(self.base_subscribed_kW)
        manque = [n for n in ("domaine_tension", "version_utilisation", "tariff_date")
                  if getattr(self, n) in (None, "")]
        if manque and not self.turpe_variable:
            raise DispatchError("Dispatch : donner turpe_variable, ou domaine_tension, "
                                "version_utilisation et tariff_date pour la lire dans la grille "
                                "(manque : %s)." % ", ".join(manque))
        if manque and any(self._options()):
            # turpe_variable ne donne que la part variable ; la part puissance
            # d'une souscription supplémentaire se lit dans la grille
            raise DispatchError(
                "Dispatch : %s obligatoire(s) même avec turpe_variable : les options qui "
                "souscrivent de la puissance (P_max_kW) se chiffrent avec la grille TURPE."
                % ", ".join(manque))

    def _gas_marginal_from_bill(self):
        """Coût marginal HTVA du MWh PCS calculé par la facture gaz (aucun calcul refait ici).

        La facture est toujours recalculée : un prix modifié après son dernier calcul
        serait sinon ignoré. Un objet sans ``calculate`` est lu tel quel."""
        bill = self.gas_bill
        if getattr(bill, "family", None) != "ATR_gaz":
            raise DispatchError("Dispatch : gas_bill doit être une facture Facture.EnergyBill de "
                                "famille « ATR_gaz » (reçu %r)." % getattr(bill, "family", None))
        if hasattr(bill, "calculate"):
            bill.calculate()
        return float(bill.marginal_price_excl_vat_EUR_MWh)

    def reserve_eligible(self, f):
        """Réserve offerte si des prix aFRR sont fournis et que l'appoint répond assez vite."""
        if not (f["afrr_up"].abs().sum() or f["afrr_down"].abs().sum()):
            return False
        if self.response_time_s is None or self.reserve_max_response_time_s is None:
            raise DispatchError("Dispatch : prix aFRR fournis sans temps de réponse de l'appoint "
                                "et du produit (response_time_s, reserve_max_response_time_s).")
        return float(self.response_time_s) <= float(self.reserve_max_response_time_s)

    def _options(self):
        if self.subscription_options is not None:
            return [tuple(o) for o in self.subscription_options]
        return [PERIODS[len(PERIODS) - k:] if k else () for k in range(len(PERIODS) + 1)]

    def _ps_costs(self, options):
        """Surcoût annuel (€/an) de souscrire P_max_kW en plus sur les plages de chaque option.

        Une seule facture TURPE du contrat actuel, et toutes les options en scénarios de
        ``TurpeCalculator.simuler_puissances_souscrites`` (pas de barème ni de calcul refait
        ici) : surcoût = Δ « CS fixe annuel (€/an) » du scénario au contrat actuel."""
        base = {p: float(self.base_subscribed_kW[p]) for p in PERIODS}
        scenarios = {}
        for option in options:
            if not option:
                continue
            new = {p: base[p] + (float(self.P_max_kW) if p in option else 0.0) for p in PERIODS}
            _check_ps(new)
            scenarios["+".join(option)] = {"PS_" + _TURPE_NAME[p]: new[p] for p in PERIODS}
        couts = {option: 0.0 for option in options if not option}
        if scenarios:
            calc = _turpe(self.domaine_tension, self.version_utilisation, base, self.tariff_date)
            with contextlib.redirect_stdout(io.StringIO()):
                sim = calc.simuler_puissances_souscrites(variations=(), scenarios=scenarios)
            cs = sim.set_index("Scénario")["CS fixe annuel (€/an)"]
            for option in options:
                if option:
                    couts[option] = float(cs["+".join(option)] - cs["Contrat actuel"])
        return couts

    # -- calcul -------------------------------------------------------------
    def gas_useful_cost_EUR_MWh(self):
        """Coût marginal du MWh utile au gaz (€/MWh), CO2 compris si payé."""
        co2 = float(self.co2_price_EUR_t or 0.0) * float(self.co2_gas_t_per_MWh_PCS or 0.0)
        return (float(self.gas_marginal_EUR_MWh_PCS) + co2) / float(self.gas_efficiency_PCS)

    def calculate(self):
        self._check()
        f = self._frame()
        turpe = self.turpe_variable or turpe_variable_EUR_MWh(
            self.domaine_tension, self.version_utilisation, self.tariff_date)
        eff = float(self.efficiency)
        c_gas = self.gas_useful_cost_EUR_MWh()
        tv = f["period"].map(lambda p: float(turpe[p])).to_numpy()
        spot = f["spot"].to_numpy()
        dt = f["dt_h"].to_numpy()
        c_elec = (spot + tv + float(self.excise_EUR_MWh)) / eff         # €/MWh utile
        margin = c_gas - c_elec                                          # €/MWh utile
        breakeven = eff * c_gas - tv - float(self.excise_EUR_MWh)       # spot d'équilibre
        q_max = float(self.P_max_kW) * eff
        q = np.minimum(f["load_kW"].to_numpy(), q_max)                   # kW utiles possibles
        p_el = q / eff                                                   # kW électriques
        runnable = p_el >= float(self.P_min_kW or 0.0) * (1 - 1e-9)
        runnable &= p_el > 0
        reserve = self.reserve_eligible(f)
        up_p = f["afrr_up"].to_numpy() if reserve else np.zeros(len(f))
        down_p = f["afrr_down"].to_numpy() if reserve else np.zeros(len(f))
        run_val = (q * margin + p_el * up_p) * dt / 1000.0               # €
        off_val = p_el * down_p * dt / 1000.0
        hours = float(dt.sum())
        years = hours / 8760.0
        load_MWh = float((f["load_kW"].to_numpy() * dt).sum() / 1000.0)

        rows, details = [], {}
        ps_couts = self._ps_costs(self._options())
        for option in self._options():
            allowed = f["period"].isin(option).to_numpy() & runnable
            run = allowed & (run_val > off_val)
            off_offer = allowed & ~run & (down_p > 0)
            sw = np.where(run, q * dt / 1000.0, 0.0)                     # MWh utiles basculés
            savings = float((np.where(run, q * margin, 0.0) * dt).sum() / 1000.0)
            up_mw = np.where(run & (up_p > 0), p_el / 1000.0, 0.0)
            down_mw = np.where(off_offer, p_el / 1000.0, 0.0)
            revenue = float(((up_mw * up_p + down_mw * down_p) * dt).sum())
            ps_year = ps_couts[option]
            ps_period = ps_year * years
            net = savings + revenue - ps_period
            mwh = float(sw.sum())
            co2 = None
            if self.co2_gas_t_per_MWh_PCS is not None and self.co2_elec_t_per_MWh is not None:
                co2 = (mwh / float(self.gas_efficiency_PCS) * float(self.co2_gas_t_per_MWh_PCS)
                       - mwh / eff * float(self.co2_elec_t_per_MWh))
            label = OPTION_LABELS.get(len(option), "+".join(option) or "aucune") \
                if self.subscription_options is None else ("+".join(option) or "aucune")
            rows.append({"option": label, "periods": "+".join(option), "MWh_switched": mwh,
                         "elec_share_pct": 100.0 * mwh / load_MWh if load_MWh else 0.0,
                         "savings_EUR": savings, "afrr_revenue_EUR": revenue,
                         "subscribed_power_cost_EUR_per_year": ps_year,
                         "subscribed_power_cost_EUR": ps_period, "net_gain_EUR": net,
                         "net_gain_EUR_per_year": net / years, "CO2_avoided_t": co2,
                         "hours_running": float(dt[run].sum())})
            details[label] = (option, run, up_mw, down_mw, sw)
        self.options = pd.DataFrame(rows).set_index("option")
        best = self.options["net_gain_EUR"].idxmax()
        option, run, up_mw, down_mw, sw = details[best]
        r = self.options.loc[best]

        self.best_option = best
        self.subscribed_kW_by_period = {
            p: float(self.base_subscribed_kW[p]) + (float(self.P_max_kW) if p in option else 0.0)
            for p in PERIODS}
        self.reserve_offered = bool(reserve)
        self.gas_useful_EUR_MWh = c_gas
        self.spot_breakeven_EUR_MWh = float((breakeven * dt).sum() / hours)
        self.elec_share_pct = float(r["elec_share_pct"])
        self.MWh_switched = float(r["MWh_switched"])
        self.savings_EUR = float(r["savings_EUR"])
        self.CO2_avoided_t = None if pd.isna(r["CO2_avoided_t"]) else float(r["CO2_avoided_t"])
        self.afrr_up_MW_mean = float((up_mw * dt).sum() / hours)
        self.afrr_down_MW_mean = float((down_mw * dt).sum() / hours)
        self.afrr_revenue_EUR = float(r["afrr_revenue_EUR"])
        self.subscribed_power_cost_EUR = float(r["subscribed_power_cost_EUR"])
        self.subscribed_power_cost_EUR_per_year = float(r["subscribed_power_cost_EUR_per_year"])
        self.net_gain_EUR = float(r["net_gain_EUR"])
        self.net_gain_EUR_per_year = float(r["net_gain_EUR_per_year"])
        self.hours_running = float(r["hours_running"])
        self.period_hours = hours
        self.payback_years = (float(self.connection_cost_EUR) / self.net_gain_EUR_per_year
                              if self.connection_cost_EUR and self.net_gain_EUR_per_year > 0
                              else None)
        self.timeseries = pd.DataFrame({
            "period": f["period"], "load_kW": f["load_kW"], "spot_EUR_MWh": f["spot"],
            "spot_breakeven_EUR_MWh": breakeven, "margin_EUR_MWh_useful": margin,
            "P_elec_kW": np.where(run, p_el, 0.0), "Q_elec_kW": np.where(run, q, 0.0),
            "Q_gas_kW": f["load_kW"].to_numpy() - np.where(run, q, 0.0),
            "afrr_up_MW": up_mw, "afrr_down_MW": down_mw}, index=f.index)
        return self
