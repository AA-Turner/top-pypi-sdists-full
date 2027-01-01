# -*- coding: utf-8 -*-
"""Consommation annuelle de chauffage par les degrés-jours, et économie avant / après.

    besoin (kWh/an) = K × 24 h × DJ(Tb) / 1000 × intermittence ;  consommation = besoin / rendement
    Tb = T intérieure − apports / K      (température d'équilibre : au-dessus, les apports gratuits suffisent)

K (W/K) : pertes par les parois ET le renouvellement d'air. Il est saisi, ou déduit de la puissance de
dimensionnement divisée par (T intérieure − T extérieure de base).

DEUX SAISIES DES DEGRÉS-JOURS, exclusives :
* ``degree_days`` : une valeur, à une base donnée. Elle est prise telle quelle ; la base contient déjà des apports
  supposés, K × (T intérieure − base), rendus dans ``gains_implied_kW``. Avec 21 °C et une base de 15,5 °C, 5,5 K de
  chauffage sont déjà offerts : ce n'est pas un bâtiment sans apports. Saisir en plus des apports est refusé ;
* ``degree_days_table`` : {base °C: degrés-jours}. DJ est interpolé à Tb, calculée avec ``gains_kW`` ; hors de la table,
  refus. ``degree_days_by_base`` construit cette table depuis des températures horaires ou journalières
  (``Building.meteo.TemperatureExterieure`` ou ``serie_meteociel``).

AVANT / APRÈS : un champ « après » vide reprend la valeur d'avant. Avec une table, Tb est recalculée : isoler abaisse
aussi la base, l'économie dépasse celle à degrés-jours constants (Krarti éq. 6.21 au lieu de 6.22).

INTERMITTENCE : trois coefficients (semaine, journée, réactivité), 1 par défaut = chauffage continu. Ils dépendent du
pays et du guide suivi : aucune table n'est fournie ici.

SOURCES (``references()``), pages du PDF : Beggs 2009, éq. 10.20 à 10.23 p. 199 à 201 ; Krarti 2011, éq. 6.13 à 6.22
p. 146 à 148 ; Doty 2016 p. 563-564 (mêmes relations).

VALIDATION (test/Reference/test_vb164_bilans_audit.py), calculé / publié :
    Beggs ex. 10.4 p. 201-203, bureaux de 190 kW : 461 636,2 / 461 636,21 kWh/an ; avec 48 kW d'apports, base
    14,94 / 14,94 °C et 430 439 / 430 244,95 kWh/an (+0,05 % : le livre arrondit le rapport de sa table à 0,932) ;
    Beggs ex. 10.5 p. 203, toiture : 68,486 / 68,486 kWh/m².an ; retour 1,95 / 1,94 an (le livre arrondit le gain) ;
    Krarti ex. 6.3 p. 163, toiture de 500 m² : 35 413 / 35 413 kWh/an ; retour 3,03 / 3,0 ans ;
    Krarti ex. 6.4 p. 164, vitrages, chauffage seul : 27 897 / 27 897 kWh/an ;
    Krarti ex. 6.5 p. 165-166, infiltrations réduites de moitié : 19 920 / 19 920 kWh/an ; retour 1,51 / 1,5 an.
    Base recalculée : égale à la somme heure par heure de K (Tb − Te)+ d'une année synthétique ; une table au pas de
    1 K surestime de 0,12 % à mi-chemin de deux bases.

LIMITES : régime établi, température intérieure constante, apports constants et toujours utiles (surestimés si le
bâtiment surchauffe) ; chauffage seulement. Un bâtiment à forte inertie ou à apports variables demande ``BuildingRC``.
"""
import math

from Facture.ProjectEconomics import simple_payback
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus


class DegreeDayHeatingError(ValueError):
    """Donnée manquante ou incohérente."""


def references():
    """Citations du modèle et de ses cas de validation."""
    from ThermodynamicCycles.References import cite
    return (cite('beggs_2009', chapter='10', page='199-203 (PDF)', note='éq. 10.20 à 10.23, Examples 10.4 et 10.5'),
            cite('krarti_2011', chapter='6', page='146-148 et 163-166 (PDF)', note='éq. 6.13 à 6.22, Examples 6.3 à 6.5'),
            cite('doty_2016', chapter='17', page='563-564 (PDF)', note="coefficient de pertes et température d'équilibre"))


def degree_days_by_base(temperatures_C, bases_C, steps_per_day=24):
    """Table {base °C: degrés-jours} d'une série régulière de températures : horaire (24 pas par jour) ou journalière (1)."""
    serie = [float(t) for t in temperatures_C]
    if not serie or not all(math.isfinite(t) for t in serie):
        raise DegreeDayHeatingError('températures : série vide ou valeur manquante')
    if not steps_per_day > 0:
        raise DegreeDayHeatingError('pas par jour : valeur positive attendue')
    return {float(b): sum(max(0.0, b - t) for t in serie) / steps_per_day for b in bases_C}


def _fr(valeur, forme='%.4g'):
    return (forme % valeur).replace('.', ',')


def _nombre(nom, valeur, maxi=math.inf, strict=True):
    if valeur is None:
        raise DegreeDayHeatingError('donnée manquante : %s' % nom)
    if not (math.isfinite(valeur) and valeur <= maxi and (valeur > 0 if strict else valeur >= 0)):
        raise DegreeDayHeatingError('%s = %r : valeur %s%s attendue' % (
            nom, valeur, 'positive' if strict else 'positive ou nulle', '' if maxi == math.inf else ', au plus %g,' % maxi))
    return float(valeur)


def _temperature(nom, valeur):
    if valeur is None:
        raise DegreeDayHeatingError('donnée manquante : %s' % nom)
    if not -60 <= valeur <= 60:
        raise DegreeDayHeatingError('%s = %r °C : −60 à 60 °C attendus' % (nom, valeur))
    return float(valeur)


def _table(table):
    """[(base, degrés-jours)] triée ; refuse une table qui ne croît pas avec la base."""
    if not isinstance(table, dict) or len(table) < 2:
        raise DegreeDayHeatingError('table des degrés-jours : {base: valeur, …} avec au moins deux bases')
    try:
        points = sorted((float(b), float(d)) for b, d in table.items())
    except (TypeError, ValueError):
        raise DegreeDayHeatingError('table des degrés-jours : base ou valeur non numérique') from None
    if not all(math.isfinite(b) and math.isfinite(d) and d >= 0 for b, d in points):
        raise DegreeDayHeatingError('table des degrés-jours : valeur négative ou manquante')
    if any(b1 == b2 or d2 < d1 for (b1, d1), (b2, d2) in zip(points, points[1:])):
        raise DegreeDayHeatingError('table des degrés-jours : les valeurs doivent croître avec la base')
    return points


def _interpoler(points, base):
    if not points[0][0] <= base <= points[-1][0]:
        raise DegreeDayHeatingError("température d'équilibre %s °C hors de la table (%s à %s °C) : la compléter" % (
            _fr(base), _fr(points[0][0]), _fr(points[-1][0])))
    for (b1, d1), (b2, d2) in zip(points, points[1:]):
        if base <= b2:
            return d1 + (d2 - d1) * (base - b1) / (b2 - b1)


class Object:
    INTERFACE = {
        'titre': 'Chauffage par degrés-jours', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'heat_loss_W_K', 'l': 'Coefficient de pertes K (parois et air)', 'u': 'W/K', 'defaut': None},
            {'k': 'design_power_kW', 'l': 'Ou puissance de dimensionnement', 'u': 'kW', 'defaut': None},
            {'k': 'T_out_design_C', 'l': 'Température extérieure de base', 'u': '°C', 'defaut': None},
            {'k': 'T_in_C', 'l': 'Température intérieure', 'u': '°C', 'defaut': None},
            {'k': 'degree_days', 'l': 'Degrés-jours (une seule base)', 'u': 'K.j/an', 'defaut': None},
            {'k': 'base_C', 'l': 'Base de ces degrés-jours', 'u': '°C', 'defaut': None},
            {'k': 'degree_days_table', 'l': 'Ou table {base °C: degrés-jours}', 'u': '', 'defaut': None},
            {'k': 'gains_kW', 'l': 'Apports gratuits moyens (avec la table)', 'u': 'kW', 'defaut': None},
            {'k': 'week_factor', 'l': 'Intermittence : semaine', 'u': '', 'defaut': 1.0},
            {'k': 'day_factor', 'l': 'Intermittence : journée', 'u': '', 'defaut': 1.0},
            {'k': 'response_factor', 'l': 'Intermittence : réactivité', 'u': '', 'defaut': 1.0},
            {'k': 'efficiency', 'l': 'Rendement saisonnier ou COP', 'u': '', 'defaut': None},
            {'k': 'heat_loss_after_W_K', 'l': 'Après : pertes K (vide = inchangé)', 'u': 'W/K', 'defaut': None},
            {'k': 'T_in_after_C', 'l': 'Après : température intérieure', 'u': '°C', 'defaut': None},
            {'k': 'gains_after_kW', 'l': 'Après : apports gratuits', 'u': 'kW', 'defaut': None},
            {'k': 'intermittence_after', 'l': 'Après : intermittence (produit)', 'u': '', 'defaut': None},
            {'k': 'efficiency_after', 'l': 'Après : rendement ou COP', 'u': '', 'defaut': None},
            {'k': 'energy_price', 'l': "Prix de l'énergie (vide = non chiffré)", 'u': 'monnaie/kWh', 'defaut': None},
            {'k': 'energy_price_after', 'l': "Après : prix de l'énergie (vide = inchangé)", 'u': 'monnaie/kWh', 'defaut': None},
            {'k': 'investment', 'l': 'Investissement (vide = non chiffré)', 'u': 'monnaie', 'defaut': None}],
        'choix': [],
        'resultats': [
            {'k': 'annual_use', 'l': 'Consommation', 'u': 'kWh/an'},
            {'k': 'heat_demand', 'l': 'Besoin de chaleur', 'u': 'kWh/an'},
            {'k': 'loss_coefficient', 'l': 'Coefficient de pertes', 'u': 'W/K'},
            {'k': 'balance_temperature', 'l': "Base retenue (température d'équilibre)", 'u': '°C'},
            {'k': 'degree_days_used', 'l': 'Degrés-jours retenus', 'u': 'K.j/an'},
            {'k': 'gains_implied_kW', 'l': 'Apports compris dans la base', 'u': 'kW'},
            {'k': 'intermittence', 'l': "Coefficient d'intermittence", 'u': ''},
            {'k': 'annual_cost', 'l': 'Coût annuel', 'u': 'monnaie/an'},
            {'k': 'annual_use_after', 'l': 'Consommation après', 'u': 'kWh/an'},
            {'k': 'balance_temperature_after', 'l': 'Base après', 'u': '°C'},
            {'k': 'degree_days_after', 'l': 'Degrés-jours après', 'u': 'K.j/an'},
            {'k': 'savings', 'l': 'Économie', 'u': 'kWh/an'},
            {'k': 'savings_pct', 'l': 'Économie', 'u': '%'},
            {'k': 'annual_gain', 'l': 'Gain annuel', 'u': 'monnaie/an'},
            {'k': 'payback', 'l': 'Temps de retour simple', 'u': 'ans'},
            {'k': 'message', 'l': 'À retenir', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        for p in self.INTERFACE['parametres']:
            setattr(self, p['k'], p['defaut'])
        self.df = []

    def _pertes(self):
        if self.heat_loss_W_K is not None:
            if self.design_power_kW is not None:
                raise DegreeDayHeatingError('coefficient de pertes ET puissance de dimensionnement : une seule saisie est lue')
            return _nombre('coefficient de pertes', self.heat_loss_W_K)
        if self.design_power_kW is None:
            raise DegreeDayHeatingError('donnée manquante : coefficient de pertes, ou puissance de dimensionnement')
        ecart = _temperature('température intérieure', self.T_in_C) - _temperature('température extérieure de base',
                                                                                    self.T_out_design_C)
        if ecart <= 0:
            raise DegreeDayHeatingError("la température extérieure de base doit être sous la température intérieure")
        return 1000 * _nombre('puissance de dimensionnement', self.design_power_kW) / ecart

    def _base(self, pertes, T_in, apports, points):
        """(température d'équilibre, degrés-jours) d'un état du bâtiment."""
        if points is None:
            return self.base_C, _nombre('degrés-jours', self.degree_days, maxi=20000)
        T_in = _temperature('température intérieure', T_in)
        Tb = T_in - 1000 * _nombre('apports gratuits (0 si aucun)', apports, strict=False) / pertes
        return Tb, _interpoler(points, Tb)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        K = self._pertes()
        rendement = _nombre('rendement', self.efficiency, maxi=30)
        points = None
        if self.degree_days_table is not None:
            if self.degree_days is not None:
                raise DegreeDayHeatingError('degrés-jours ET table : une seule saisie est lue')
            if self.base_C is not None:
                raise DegreeDayHeatingError("la base se déduit des apports quand une table est saisie : vider « base »")
            points = _table(self.degree_days_table)
        else:
            if any(v is not None for v in (self.gains_kW, self.gains_after_kW, self.T_in_after_C)):
                raise DegreeDayHeatingError("apports ou nouvelle consigne : la base change, saisir la table des degrés-jours "
                                            "par base au lieu d'une seule valeur")
            if self.base_C is not None:
                _temperature('base des degrés-jours', self.base_C)
        coefficients = [_nombre('intermittence', c, maxi=2) for c in (self.week_factor, self.day_factor, self.response_factor)]

        def besoin(pertes, dj, intermittence):
            return pertes * 24 * dj / 1000 * intermittence

        self.loss_coefficient = K
        self.intermittence = math.prod(coefficients)
        self.balance_temperature, self.degree_days_used = self._base(K, self.T_in_C, self.gains_kW, points)
        if self.balance_temperature is not None and self.T_in_C is not None:
            self.gains_implied_kW = K * (_temperature('température intérieure', self.T_in_C) - self.balance_temperature) / 1000
            if self.gains_implied_kW < 0:
                raise DegreeDayHeatingError('base %s °C au-dessus de la température intérieure' % _fr(self.base_C))
        self.heat_demand = besoin(K, self.degree_days_used, self.intermittence)
        self.annual_use = self.heat_demand / rendement
        gain = None
        prix = None if self.energy_price is None else _nombre("prix de l'énergie", self.energy_price)
        if prix is not None:
            self.annual_cost = self.annual_use * prix
        messages = []
        if points is None and self.gains_implied_kW:
            messages.append('Cette base suppose déjà %s kW d\'apports gratuits.' % _fr(self.gains_implied_kW))

        if any(v is not None for v in (self.heat_loss_after_W_K, self.T_in_after_C, self.gains_after_kW,
                                       self.intermittence_after, self.efficiency_after)):
            def apres(valeur, avant):
                return avant if valeur is None else valeur
            K2 = _nombre('pertes après', apres(self.heat_loss_after_W_K, K))
            self.balance_temperature_after, self.degree_days_after = self._base(
                K2, apres(self.T_in_after_C, self.T_in_C), apres(self.gains_after_kW, self.gains_kW), points)
            self.annual_use_after = besoin(K2, self.degree_days_after, _nombre(
                'intermittence après', apres(self.intermittence_after, self.intermittence), maxi=8)) \
                / _nombre('rendement après', apres(self.efficiency_after, rendement), maxi=30)
            self.savings = self.annual_use - self.annual_use_after
            if self.annual_use > 0:
                self.savings_pct = 100 * self.savings / self.annual_use
            if self.savings <= 0:
                messages.append('Aucune économie.')
            elif points is None and K2 < K:
                messages.append('Degrés-jours gardés constants : économie plutôt sous-estimée.')
            if prix is not None:
                if self.energy_price_after is None:
                    gain = self.savings * prix
                else:                                   # autre énergie, par exemple du gaz à l'électricité
                    gain = self.annual_use * prix - self.annual_use_after * _nombre(
                        "prix de l'énergie après", self.energy_price_after)
                self.annual_gain = gain
        if self.investment is not None:
            investissement = _nombre('investissement', self.investment)
            if gain is None:
                messages.append("Temps de retour non calculé : il faut un état « après » et le prix de l'énergie.")
            elif gain > 0:
                self.payback = simple_payback(investissement, gain)
        self.message = ' '.join(messages) or 'Le chauffage démarre sous %s dehors.' % (
            'la base' if self.balance_temperature is None else _fr(self.balance_temperature, '%.1f') + ' °C')
        self.df = build_df(self, {'%s (%s)' % (r['l'], r['u']) if r['u'] else r['l']: getattr(self, r['k'])
                                  for g in ('parametres', 'resultats') for r in self.INTERFACE[g]})
        return self.df
