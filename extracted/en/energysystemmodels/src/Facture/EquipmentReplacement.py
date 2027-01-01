# -*- coding: utf-8 -*-
"""Remplacement ou réglage d'un équipement : économie due au meilleur rendement, gain et temps de retour.

À service rendu égal (arbre, froid, chaleur, puissance transformée), la consommation est
``service / rendement`` ; un COP se saisit comme un rendement supérieur à 1. Deux saisies, exclusives :

* ``useful_power``, ``hours`` et ``load_factor`` : consommation = puissance utile × heures × charge / rendement ;
* ``use_before`` : consommation annuelle constatée, dans n'importe quelle unité (kWh, litres, tonnes, tep).
  L'économie vaut alors ``use_before × (1 − rendement avant / rendement après)``.

``useful_power_after`` (option) : puissance utile après travaux quand elle change, avec la première saisie seulement.
Un moteur à haut rendement glisse moins et fait tourner sa pompe plus vite ; une pompe rognée demande moins à l'arbre.

SOURCE (``references()``) : Krarti 2011, éq. (5.15), (5.16) p. 111, (8.4) p. 204 et (9.12) p. 229. Pages du PDF.

VALIDATION (test/Reference/test_vb164_livres_audit.py), calculé / publié, Krarti 2011 :
    Example 5.2 p. 111, moteur de 10 hp, 85 → 91,7 % : 2 565,0 / 2 565 kWh/an ; retour 1,17 / 1,2 an ;
    Example 5.5 p. 127, transformateur 500 kVA, 99 → 99,5 % : 5 710,4 / 5 710 et 10 963,9 / 10 964 kWh/an ;
    retours 5,00 / 5,0 et 2,61 / 2,6 ans à 0,07 $/kWh (l'énoncé écrit 0,10 $/kWh : coquille du livre) ;
    Example 8.2 p. 207, réglage d'une chaudière, 78 → 84 % : 107 143 / 107 140 L/an ; retour 0,93 / 1,0 an ;
    Example 9.2 p. 229, groupe froid de 800 kW, COP 3,5 → 4,5 : 50 794 / 50 800 kWh/an ; retour 4,22 / 4,2 ans ;
    Example 9.3 p. 231, eau glacée relevée de 2,5 K, COP 4,0 → 4,32 : 13 889 / 13 890 kWh/an ; 972 / 970 $/an.
Desai 2015 (test/Reference/test_vb164_desai_electricite.py), pages du PDF :
    Example 9.2 p. 201 : 304 762 / 304 800 roupies/an ; Example 11.4 p. 254 : 2 603 / 2 600 roupies/an, 10,0 / 10 mois ;
    Example 11.3 p. 248, courroie 93 → 98 % : 26 786 / 27 300 kWh/an, le livre arrondit 5,10 % à 5,2 % ;
    Example 12.A.3 p. 269, pompe à 76 ou 82 % : 83,9 kW d'écart pour 10,94 publiés, FAUX d'après ses propres données.

``useful_power_after`` (test/Reference/test_vb164_combustion_et_eclairage.py) :
    Turner 2005 p. 315 (PDF), moteur neuf à 1 790 au lieu de 1 775 tr/min : gain de 261,8 / 262 $/an, 904 sans l'option ;
    Rossiter et Jones 2015, pages du PDF, p. 214 : 41,6 / 41,6 kW, 26 600 $/an ; p. 226 : 493,2 / 493 kW, 345 635 / 345 500 $/an.

``energy_unit`` et ``currency`` sont des libellés ; aucun prix n'a de valeur par défaut.

LIMITES : rendements moyens sur l'année, mêmes heures et même taux de charge après travaux, prix constant, sans prime de puissance ni
entretien. Ne pas additionner deux actions qui portent sur la même consommation.
"""
import math

from Facture.ProjectEconomics import simple_payback
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus


class EquipmentReplacementError(ValueError):
    """Donnée manquante ou incohérente."""


def references():
    """Citations du modèle et de ses cas de validation."""
    from ThermodynamicCycles.References import cite
    return (cite('krarti_2011', chapter='5', page='111 et 127', note='éq. 5.15 et 5.16, Examples 5.2 et 5.5'),
            cite('krarti_2011', chapter='8', page='204 et 207', note='éq. 8.4, Example 8.2'),
            cite('krarti_2011', chapter='9', page='229 et 231', note='éq. 9.12, Examples 9.2 et 9.3'),
            cite('turner_2005', chapter='11', page='315 (PDF)', note='moteur plus rapide, puissance utile après travaux'),
            cite('rossiter_jones_2015', page='214 et 226 (PDF)', note='vanne ou vitesse, ventilateur'))


def _positif(nom, valeur):
    if valeur is None:
        raise EquipmentReplacementError('donnée manquante : %s' % nom)
    if not (math.isfinite(valeur) and valeur > 0):
        raise EquipmentReplacementError('%s = %r : valeur positive attendue' % (nom, valeur))
    return float(valeur)


class Object:
    INTERFACE = {
        'titre': "Remplacement d'équipement", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'useful_power', 'l': 'Puissance utile (arbre, froid, chaleur)', 'u': 'kW', 'defaut': None},
            {'k': 'useful_power_after', 'l': 'Puissance utile après travaux (vide = inchangée)', 'u': 'kW',
             'defaut': None},
            {'k': 'hours', 'l': 'Heures de marche par an', 'u': 'h', 'defaut': None},
            {'k': 'load_factor', 'l': 'Taux de charge moyen (0 à 1)', 'u': '', 'defaut': 1.0},
            {'k': 'use_before', 'l': 'Ou consommation annuelle constatée', 'u': 'unité/an', 'defaut': None},
            {'k': 'efficiency_before', 'l': 'Rendement ou COP avant', 'u': '', 'defaut': None},
            {'k': 'efficiency_after', 'l': 'Rendement ou COP après', 'u': '', 'defaut': None},
            {'k': 'energy_price', 'l': "Prix de l'énergie (vide = non chiffré)", 'u': 'monnaie/unité', 'defaut': None},
            {'k': 'investment', 'l': 'Surcoût ou investissement (vide = non chiffré)', 'u': 'monnaie', 'defaut': None},
            {'k': 'energy_unit', 'l': "Unité d'énergie (libellé)", 'u': '', 'defaut': 'kWh'},
            {'k': 'currency', 'l': 'Monnaie (libellé)', 'u': '', 'defaut': ''}],
        'choix': [],
        'resultats': [
            {'k': 'annual_use_before', 'l': 'Consommation avant', 'u': 'unité/an'},
            {'k': 'annual_use_after', 'l': 'Consommation après', 'u': 'unité/an'},
            {'k': 'savings', 'l': 'Économie', 'u': 'unité/an'},
            {'k': 'savings_pct', 'l': 'Économie', 'u': '%'},
            {'k': 'annual_gain', 'l': 'Gain annuel', 'u': 'monnaie/an'},
            {'k': 'payback', 'l': 'Temps de retour simple', 'u': 'ans'},
            {'k': 'message', 'l': 'À retenir', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.useful_power = self.hours = self.use_before = None
        self.useful_power_after = None
        self.load_factor = 1.0
        self.efficiency_before = self.efficiency_after = None
        self.energy_price = self.investment = None
        self.energy_unit, self.currency = 'kWh', ''
        self.df = []

    def _consommation_avant(self, rendement):
        if self.use_before is not None:
            if self.useful_power is not None or self.hours is not None or self.useful_power_after is not None:
                raise EquipmentReplacementError(
                    'consommation constatée saisie : vider la puissance utile et les heures, une seule saisie est lue')
            return _positif('consommation annuelle constatée', self.use_before)
        charge = _positif('taux de charge', self.load_factor)
        heures = _positif('heures par an', self.hours)
        if charge > 1:
            raise EquipmentReplacementError('taux de charge %r : fraction de 0 à 1 attendue (0,8 pour 80 %%)' % charge)
        if heures > 8784:
            raise EquipmentReplacementError('heures par an %r : 8 784 au plus' % heures)
        return _positif('puissance utile', self.useful_power) * heures * charge / rendement

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        avant = _positif('rendement avant', self.efficiency_before)
        apres = _positif('rendement après', self.efficiency_after)
        if max(avant, apres) > 30:
            raise EquipmentReplacementError('rendement supérieur à 30 : saisir une fraction (0,85 pour 85 %) ou un COP')
        self.annual_use_before = self._consommation_avant(avant)
        self.annual_use_after = self.annual_use_before * avant / apres
        if self.useful_power_after is not None:
            self.annual_use_after *= _positif('puissance utile après travaux', self.useful_power_after) / self.useful_power
        self.savings = self.annual_use_before - self.annual_use_after
        self.savings_pct = 100 * self.savings / self.annual_use_before
        messages = []
        if self.savings <= 0:
            messages.append("Aucune économie : le rendement ne s'améliore pas." if self.useful_power_after is None else
                            "Aucune économie : la puissance utile après travaux annule le gain de rendement.")
        gain = None
        if self.energy_price is not None:
            gain = self.annual_gain = self.savings * _positif("prix de l'énergie", self.energy_price)
        if self.investment is not None:
            if gain is None:
                messages.append("Temps de retour non calculé : prix de l'énergie manquant.")
            elif gain > 0:
                self.payback = simple_payback(_positif('investissement', self.investment), gain)
        self.message = ' '.join(messages) or '%s %s économisés par an.' % (
            ('%.6g' % self.savings).replace('.', ','), self.energy_unit or 'unités')
        self.df = build_df(self, {'%s (%s)' % (r['l'], r['u']) if r['u'] else r['l']: getattr(self, r['k'])
                                  for r in self.INTERFACE['resultats']})
        return self.df
