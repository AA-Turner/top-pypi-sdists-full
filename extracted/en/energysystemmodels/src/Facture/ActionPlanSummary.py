# -*- coding: utf-8 -*-
"""Synthèse des actions d'un audit : retour de chaque action, prix implicite de l'énergie, total.

Chaque action porte l'énergie et le gain d'une année et son investissement, dans les mêmes unités pour toutes.
La classe calcule :

* le retour en mois, 12 × ``ProjectEconomics.simple_payback`` ;
* le prix implicite, gain / énergie. Une action dont le prix s'écarte de la médiane de plus de
  ``price_tolerance`` est signalée : énergie ou gain mal reporté, ou autre énergie. Rien n'est corrigé ;
* le total, son retour et, si les données sont saisies, sa part de la consommation du site et son écart avec
  l'économie annoncée par l'audit, signalé au-delà de la même tolérance.

``price_tolerance`` (0,05) est un réglage de contrôle choisi pour ce module, pas une valeur publiée.

SOURCE (``references()``) : Towler & Sinnott 2022, éq. (9.15) p. 316, pour le retour simple.

VALIDATION : retours de quatre actions d'une aciérie (Dutta 2023, p. PDF 157 à 162) et de onze actions d'usines (Ashok
Kumar 2023, p. PDF 72 à 186), à 0,8 mois près ; l'énergie fausse de Dutta p. 159 ressort en prix atypique
(test/Reference/test_vb164_doty_et_industries.py). Calcul contrôlé à la main (test_vb151_droite_rentabilite_actions.py) ;
une scène rejoue le tableau anonyme de huit actions d'un audit (test/PyqtSimulator/test_scenes_audit_energetique.py).

UNITÉS : ``energy_unit`` et ``currency`` sont des libellés, repris dans les textes ; aucune conversion n'est faite et
aucun prix de l'énergie n'est supposé.

LIMITES : les énergies sont ADDITIONNÉES. Deux actions sur le même flux ne s'additionnent pas, leurs effets se
multiplient : le total est alors un majorant. Pas d'actualisation (voir ``ProjectProfitability``).
"""
import math
from statistics import median

from Facture.ProjectEconomics import simple_payback
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus


class ActionPlanError(ValueError):
    """Tableau d'actions incomplet ou incohérent."""


def references():
    """Citations du modèle."""
    from Facture.ProjectEconomics import SOURCES
    return (SOURCES['simple_payback'],)


def _fr(valeur, chiffres=4):
    return ('%.*g' % (chiffres, valeur)).replace('.', ',')


class Object:
    INTERFACE = {
        'titre': 'Synthèse des actions', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'actions', 'l': "Actions [('nom', énergie/an, gain/an, investissement), …]", 'u': '',
             'defaut': None},
            {'k': 'site_consumption', 'l': 'Consommation du site (facultatif)', 'u': 'énergie/an', 'defaut': None},
            {'k': 'announced_savings', 'l': "Économie annoncée par l'audit (facultatif)", 'u': 'énergie/an',
             'defaut': None},
            {'k': 'price_tolerance', 'l': 'Écart signalé, prix et bouclage (0,05 = 5 %)', 'u': '', 'defaut': 0.05},
            {'k': 'energy_unit', 'l': "Unité d'énergie (libellé)", 'u': '', 'defaut': ''},
            {'k': 'currency', 'l': 'Monnaie (libellé)', 'u': '', 'defaut': ''}],
        'choix': [],
        'resultats': [
            {'k': 'paybacks', 'l': 'Retours par action', 'u': 'mois'},
            {'k': 'total_energy', 'l': 'Énergie économisée, total', 'u': 'énergie/an'},
            {'k': 'total_gain', 'l': 'Gain total', 'u': 'monnaie/an'},
            {'k': 'total_investment', 'l': 'Investissement total', 'u': 'monnaie'},
            {'k': 'total_payback', 'l': 'Retour du total', 'u': 'mois'},
            {'k': 'median_price', 'l': 'Prix implicite médian', 'u': 'monnaie/énergie'},
            {'k': 'atypical', 'l': 'Prix atypiques', 'u': ''},
            {'k': 'site_share_pct', 'l': 'Part de la consommation du site', 'u': '%'},
            {'k': 'announced_gap_pct', 'l': "Écart du total à l'économie annoncée", 'u': '%'},
            {'k': 'message', 'l': 'À retenir', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.actions = self.site_consumption = self.announced_savings = None
        self.price_tolerance, self.energy_unit, self.currency = 0.05, '', ''
        #: tableau par action : energie, gain, investissement, retour_mois, prix, atypique
        self.table = None
        self.df = []

    def _lignes(self):
        if not isinstance(self.actions, (list, tuple)) or not self.actions:
            raise ActionPlanError("tableau d'actions vide : [('nom', énergie, gain, investissement), …]")
        lignes, noms = [], set()
        for i, action in enumerate(self.actions, 1):
            if not isinstance(action, (list, tuple)) or len(action) != 4:
                raise ActionPlanError('action %d : quatre valeurs attendues (nom, énergie, gain, investissement ; '
                                      'décimales : point, pas virgule)' % i)
            nom = str(action[0]).strip()
            if not nom or nom in noms:
                raise ActionPlanError('action %d : nom vide ou déjà utilisé (« %s »)' % (i, nom))
            noms.add(nom)
            try:
                energie, gain, invest = (float(v) for v in action[1:])
            except (TypeError, ValueError):
                raise ActionPlanError('action « %s » : valeur manquante ou non numérique' % nom) from None
            if not all(map(math.isfinite, (energie, gain, invest))) or energie < 0 or invest < 0 or gain <= 0:
                raise ActionPlanError('action « %s » : énergie et investissement positifs ou nuls, gain strictement '
                                      'positif attendus' % nom)
            lignes.append((nom, energie, gain, invest))
        return lignes

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        self.table = None
        lignes = self._lignes()
        for libelle, v in (('consommation du site', self.site_consumption),
                           ('économie annoncée', self.announced_savings)):
            if v is not None and not (math.isfinite(v) and v > 0):
                raise ActionPlanError('%s %r : valeur positive attendue' % (libelle, v))
        if not 0 < self.price_tolerance <= 1:
            raise ActionPlanError('écart signalé %r : fraction entre 0 et 1 attendue' % self.price_tolerance)

        import pandas as pd
        t = pd.DataFrame(lignes, columns=['action', 'energie', 'gain', 'investissement']).set_index('action')
        t['retour_mois'] = [12 * simple_payback(i, g) for i, g in zip(t['investissement'], t['gain'])]
        t['prix'] = [g / e if e else float('nan') for e, g in zip(t['energie'], t['gain'])]
        t['atypique'] = False
        messages, prix = [], t['prix'].dropna()
        if len(prix):
            self.median_price = float(median(prix))
        if len(prix) >= 3:
            t['atypique'] = (t['prix'] / self.median_price - 1).abs() > self.price_tolerance
            suspects = t.index[t['atypique']]
            self.atypical = ' ; '.join('%s : %s' % (k, _fr(t.at[k, 'prix'])) for k in suspects) or 'aucun'
            if len(suspects):
                unite = ' %s/%s' % (self.currency, self.energy_unit) if self.currency and self.energy_unit else ''
                messages.append('Prix implicite à vérifier : %s (médiane %s%s).'
                                % (', '.join(suspects), _fr(self.median_price), unite))
        else:
            self.atypical = 'non jugé (moins de 3 prix)'
        self.paybacks = ' ; '.join('%s %s' % (k, ('%.1f' % v).replace('.', ',')) for k, v in t['retour_mois'].items())
        self.total_energy, self.total_gain, self.total_investment = (
            float(t[c].sum()) for c in ('energie', 'gain', 'investissement'))
        self.total_payback = 12 * simple_payback(self.total_investment, self.total_gain)
        if self.site_consumption is not None:
            self.site_share_pct = 100 * self.total_energy / self.site_consumption
            if self.site_share_pct > 100:
                messages.append('IMPOSSIBLE : le total dépasse la consommation du site.')
        if self.announced_savings is not None:
            self.announced_gap_pct = 100 * (self.total_energy / self.announced_savings - 1)
            if abs(self.announced_gap_pct) > 100 * self.price_tolerance:
                messages.append("Le total ne boucle pas avec l'économie annoncée (%s contre %s%s)."
                                % (_fr(self.total_energy, 6), _fr(self.announced_savings, 6),
                                   ' %s' % self.energy_unit if self.energy_unit else ''))
        if len(t) > 1:
            messages.append('Total par simple addition : majorant si des actions portent sur le même flux.')
        self.table = t
        self.message = ' '.join(messages)
        self.df = build_df(self, {r['l']: getattr(self, r['k']) for r in self.INTERFACE['resultats']})
        return self.df
