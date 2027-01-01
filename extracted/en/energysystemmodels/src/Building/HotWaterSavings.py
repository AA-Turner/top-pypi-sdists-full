# -*- coding: utf-8 -*-
"""Eau chaude d'un point de puisage (douche, robinet) ou d'un bâtiment : eau, énergie et coût par an, avant et après.

    volume = débit × durée × puisages par jour × jours      (ou volume par jour × jours)
    énergie = volume × ρ × [h(T puisage + chute en ligne) − h(T eau froide)] / rendement        (propriétés : CoolProp)

« T puisage » est la température de l'eau MITIGÉE au point d'usage et le volume est celui qui en sort. Le volume d'eau chaude
tiré du ballon est plus petit : ``hot_share`` = (T puisage − T froide) / (T eau chaude − T froide), rendu si la température de
l'eau chaude est saisie. L'énergie est la même dans les deux comptes : ne pas appliquer cette part une seconde fois.

``line_drop_K`` : refroidissement entre le ballon et le point d'usage. Calorifuger les conduites le réduit.

AVANT / APRÈS : un champ « après » vide reprend la valeur d'avant.

SOURCES (``references()``), pages du PDF : Krarti 2011, éq. 15.1, Examples 15.1 et 15.3, p. 326 à 330 ; Shapiro 2016, p. 211.

VALIDATION (test/Reference/test_vb164_etancheite_eau_chaude.py), calculé / publié :
    Krarti ex. 15.1, pomme de douche 2,5 → 1,6 gal/min : 20,44 / 20,44 m³/an ; 757 / 763 kWh/an ; 75 / 75 $/an ;
    Krarti ex. 15.3, bureaux de 1 000 personnes : 246,3 / 249,0 MWh/an de fioul ; chute en ligne ramenée de 20 à 10 °F :
    860 / 869 $/an ;
    Shapiro p. 211, eau mitigée à 100 °F : part d'eau chaude 0,60 / 0,60.
    Écart de −0,8 à −1,1 % sur l'énergie : le livre compte 8,33 lb/gal, la masse d'eau FROIDE, pour un volume puisé chaud.

LIMITES : pertes du ballon et de la boucle de circulation non comprises (``ThermodynamicCycles.Tank``) ; aucune durée ni aucun
nombre de puisages n'est supposé. Une douche à débit réduit peut durer plus longtemps : saisir la durée après.
"""
import math

from CoolProp.CoolProp import PropsSI

from Facture.ProjectEconomics import simple_payback
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

P_EAU = 3e5                                              # Pa, eau liquide jusqu'à 130 °C


class HotWaterSavingsError(ValueError):
    """Donnée manquante ou incohérente."""


def references():
    """Citations du modèle et de ses cas de validation."""
    from ThermodynamicCycles.References import cite
    return (cite('krarti_2011', chapter='15', page='326-330 (PDF)', note='éq. 15.1, Examples 15.1 et 15.3'),
            cite('shapiro_2016', chapter='12', page='211 (PDF)', note="part d'eau chaude d'un puisage"))


def _nombre(nom, valeur, maxi=math.inf, strict=True):
    if valeur is None:
        raise HotWaterSavingsError('donnée manquante : %s' % nom)
    if isinstance(valeur, bool) or not isinstance(valeur, (int, float)) or not (
            math.isfinite(valeur) and valeur <= maxi and (valeur > 0 if strict else valeur >= 0)):
        raise HotWaterSavingsError('%s = %r : valeur %s%s attendue' % (
            nom, valeur, 'positive' if strict else 'positive ou nulle', '' if maxi == math.inf else ', au plus %g,' % maxi))
    return float(valeur)


def heat_per_m3(T_use_C, T_cold_C, line_drop_K=0.0):
    """Chaleur (kWh) pour 1 m³ puisé à ``T_use_C`` depuis une eau froide à ``T_cold_C``."""
    if not 0 < T_cold_C < T_use_C <= T_use_C + line_drop_K <= 100:
        raise HotWaterSavingsError('températures : 0 < eau froide < puisage, et 100 °C au plus en sortie de ballon')
    h = [PropsSI('H', 'T', t + 273.15, 'P', P_EAU, 'Water') for t in (T_cold_C, T_use_C + line_drop_K)]
    return PropsSI('D', 'T', T_use_C + 273.15, 'P', P_EAU, 'Water') * (h[1] - h[0]) / 3.6e6


class Object:
    INTERFACE = {
        'titre': "Économies d'eau chaude", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'flow_L_min', 'l': 'Débit au point de puisage', 'u': 'L/min', 'defaut': None},
            {'k': 'minutes', 'l': "Durée d'un puisage", 'u': 'min', 'defaut': None},
            {'k': 'uses_per_day', 'l': 'Puisages par jour', 'u': '1/j', 'defaut': None},
            {'k': 'volume_L_day', 'l': 'Ou volume puisé par jour', 'u': 'L/j', 'defaut': None},
            {'k': 'days', 'l': "Jours d'usage par an", 'u': 'j/an', 'defaut': None},
            {'k': 'T_use_C', 'l': "Température de l'eau puisée", 'u': '°C', 'defaut': None},
            {'k': 'T_cold_C', 'l': "Température de l'eau froide", 'u': '°C', 'defaut': None},
            {'k': 'line_drop_K', 'l': 'Refroidissement en ligne', 'u': 'K', 'defaut': 0.0},
            {'k': 'T_hot_C', 'l': "Température de l'eau chaude (vide = part non calculée)", 'u': '°C', 'defaut': None},
            {'k': 'efficiency', 'l': 'Rendement de production ou COP', 'u': '', 'defaut': None},
            {'k': 'flow_after_L_min', 'l': 'Après : débit', 'u': 'L/min', 'defaut': None},
            {'k': 'minutes_after', 'l': "Après : durée d'un puisage", 'u': 'min', 'defaut': None},
            {'k': 'volume_after_L_day', 'l': 'Après : volume par jour', 'u': 'L/j', 'defaut': None},
            {'k': 'T_use_after_C', 'l': "Après : température de l'eau puisée", 'u': '°C', 'defaut': None},
            {'k': 'line_drop_after_K', 'l': 'Après : refroidissement en ligne', 'u': 'K', 'defaut': None},
            {'k': 'efficiency_after', 'l': 'Après : rendement ou COP', 'u': '', 'defaut': None},
            {'k': 'energy_price', 'l': "Prix de l'énergie (vide = non chiffré)", 'u': 'monnaie/kWh', 'defaut': None},
            {'k': 'water_price', 'l': "Prix de l'eau et de l'assainissement", 'u': 'monnaie/m³', 'defaut': None},
            {'k': 'investment', 'l': 'Investissement (vide = non chiffré)', 'u': 'monnaie', 'defaut': None}],
        'choix': [],
        'resultats': [
            {'k': 'volume_year', 'l': 'Eau puisée', 'u': 'm³/an'},
            {'k': 'energy_year', 'l': 'Énergie consommée', 'u': 'kWh/an'},
            {'k': 'cost_year', 'l': 'Coût annuel (eau et énergie)', 'u': 'monnaie/an'},
            {'k': 'hot_share', 'l': "Part d'eau chaude dans le puisage", 'u': ''},
            {'k': 'volume_after', 'l': 'Après : eau puisée', 'u': 'm³/an'},
            {'k': 'energy_after', 'l': 'Après : énergie consommée', 'u': 'kWh/an'},
            {'k': 'water_savings', 'l': "Économie d'eau", 'u': 'm³/an'},
            {'k': 'energy_savings', 'l': "Économie d'énergie", 'u': 'kWh/an'},
            {'k': 'energy_savings_pct', 'l': "Économie d'énergie", 'u': '%'},
            {'k': 'water_gain', 'l': "Gain sur l'eau", 'u': 'monnaie/an'},
            {'k': 'energy_gain', 'l': "Gain sur l'énergie", 'u': 'monnaie/an'},
            {'k': 'annual_gain', 'l': 'Gain annuel', 'u': 'monnaie/an'},
            {'k': 'payback', 'l': 'Temps de retour simple', 'u': 'ans'},
            {'k': 'message', 'l': 'À retenir', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        for p in self.INTERFACE['parametres']:
            setattr(self, p['k'], p['defaut'])
        self.df = []

    def _volume(self, par_jour, debit, minutes, jours):
        if par_jour is not None:
            return _nombre('volume par jour', par_jour) * jours / 1000
        return _nombre('débit', debit) * _nombre("durée d'un puisage", minutes) * _nombre(
            'puisages par jour', self.uses_per_day) * jours / 1000

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        puisage = (self.flow_L_min, self.minutes, self.uses_per_day)
        if self.volume_L_day is not None and any(v is not None for v in puisage + (self.flow_after_L_min, self.minutes_after)):
            raise HotWaterSavingsError('volume par jour ET débit, durée ou puisages : une seule saisie est lue')
        if self.volume_after_L_day is not None and self.volume_L_day is None:
            raise HotWaterSavingsError('volume par jour après : saisir aussi le volume avant')
        jours = _nombre("jours d'usage", self.days, 366)
        rendement = _nombre('rendement', self.efficiency, 30)
        T, T_froide = _nombre("température de l'eau puisée", self.T_use_C, 100), _nombre("température de l'eau froide", self.T_cold_C, 100)
        chute = _nombre('refroidissement en ligne', self.line_drop_K, 100, strict=False)
        self.volume_year = self._volume(self.volume_L_day, self.flow_L_min, self.minutes, jours)
        self.energy_year = self.volume_year * heat_per_m3(T, T_froide, chute) / rendement
        if self.T_hot_C is not None:
            if not T <= _nombre("température de l'eau chaude", self.T_hot_C, 100):
                raise HotWaterSavingsError("eau chaude moins chaude que l'eau puisée")
            self.hot_share = (T - T_froide) / (self.T_hot_C - T_froide)
        prix_e = None if self.energy_price is None else _nombre("prix de l'énergie", self.energy_price)
        prix_v = None if self.water_price is None else _nombre("prix de l'eau", self.water_price)
        if prix_e is not None or prix_v is not None:
            self.cost_year = self.energy_year * (prix_e or 0) + self.volume_year * (prix_v or 0)
        messages, gain = [], None

        def apres(valeur, avant):
            return avant if valeur is None else valeur
        if any(v is not None for v in (self.flow_after_L_min, self.minutes_after, self.volume_after_L_day, self.T_use_after_C,
                                       self.line_drop_after_K, self.efficiency_after)):
            self.volume_after = self._volume(apres(self.volume_after_L_day, self.volume_L_day),
                                             apres(self.flow_after_L_min, self.flow_L_min), apres(self.minutes_after, self.minutes), jours)
            self.energy_after = self.volume_after * heat_per_m3(
                _nombre('température après', apres(self.T_use_after_C, T), 100), T_froide,
                _nombre('refroidissement après', apres(self.line_drop_after_K, chute), 100, strict=False)) / _nombre(
                    'rendement après', apres(self.efficiency_after, rendement), 30)
            self.water_savings = self.volume_year - self.volume_after
            self.energy_savings = self.energy_year - self.energy_after
            self.energy_savings_pct = 100 * self.energy_savings / self.energy_year
            if self.energy_savings <= 0:
                messages.append("Aucune économie d'énergie.")
            if prix_v is not None:
                self.water_gain = self.water_savings * prix_v
            if prix_e is not None:
                self.energy_gain = self.energy_savings * prix_e
            if prix_e is not None or prix_v is not None:
                gain = self.annual_gain = (self.water_gain or 0) + (self.energy_gain or 0)
                if prix_v is None and self.water_savings > 0:
                    messages.append("Eau économisée non chiffrée : prix de l'eau vide.")
        if self.investment is not None:
            investissement = _nombre('investissement', self.investment)
            if gain is None:
                messages.append('Temps de retour non calculé : il faut un état « après » et un prix.')
            elif gain > 0:
                self.payback = simple_payback(investissement, gain)
        self.message = ' '.join(messages) or '%s kWh par m³ puisé.' % ('%.1f' % (self.energy_year / self.volume_year)).replace('.', ',')
        self.df = build_df(self, {'%s (%s)' % (r['l'], r['u']) if r['u'] else r['l']: getattr(self, r['k'])
                                  for g in ('parametres', 'resultats') for r in self.INTERFACE[g]})
        return self.df
