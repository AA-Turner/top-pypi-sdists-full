# -*- coding: utf-8 -*-
"""Rentabilité d'une action : temps de retour simple, VAN et TRI.

Habillage de ``Facture.ProjectEconomics`` (``simple_payback``, ``npv``, ``irr``), sans autre formule. Deux
saisies, exclusives :

* investissement, gain annuel constant et durée ;
* ``cash_flows``, la liste des flux nets, année 0 comprise (investissement négatif). Le temps de retour est
  alors l'investissement divisé par le flux annuel MOYEN, éq. (9.15) de Towler & Sinnott.

Une grandeur qui n'existe pas (TRI de flux à plusieurs changements de signe, retour d'un projet qui ne
rembourse jamais) vaut None et ``message`` donne la raison.

SOURCE (``references()``) : Towler & Sinnott 2022, ch. 9, éq. (9.15), (9.20), (9.21).

VALIDATION (test/Reference/test_vb151_droite_rentabilite_actions.py), calculé / publié :
    Towler & Sinnott 2022, Example 9.4 p. 320 : VAN à 12 % 146,398 / 146,40 M$ ; TRI 44,348 / 44,35 % ;
    BREF efficacité énergétique 2009, Table 3.26 p. 225 (5 000 EUR, 717 EUR/an, 10 ans, 5 %) : VAN 536,5 / 536 ;
    retour 6,97 / 7,0 ans ; TRI 7,16 % pour 6,7 % publié. Le TRI publié est faux : à 6,7 % la VAN vaut +106.
    Desai 2015, Examples 2.1 et 2.2 p. 64 du PDF (test/Reference/test_vb164_desai_electricite.py) : VAN à 12 % 8 956 / 8 955 ;
    TRI 17,2821 / 17,2821 %. Tableau 2.3 : VAN à 16 % de 7 139 publiée, FAUSSE ; elle vaut 2 036.
    Desai 2015, étude de cas p. 125 du PDF (test/Reference/test_vb164_desai_vapeur.py), four à induction de 1 000 000 de
    roupies qui en économise 519 625 par an : retour 1,92 / 1,92 an.

``currency`` est un libellé repris dans ``message`` ; ni monnaie, ni taux, ni durée n'ont de valeur par défaut.

LIMITES : monnaie constante, sans impôt, subvention ni emprunt, sauf si les flux saisis les contiennent ;
flux en fin d'année ; année 0 non actualisée.
"""
import math

from Facture.ProjectEconomics import ProjectEconomicsError, irr, npv, simple_payback
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

#: durée maximale acceptée (ans) : garde de saisie, pas une donnée économique
MAX_YEARS = 100


def references():
    """Citations du modèle : celles de ``ProjectEconomics`` et le second cas de validation."""
    from Facture.ProjectEconomics import SOURCES
    from ThermodynamicCycles.References import cite
    return tuple(SOURCES[k] for k in ('simple_payback', 'npv', 'irr', 'example_9_4')) + (
        cite('ec_bref_ene_2009', chapter='3', table='3.26', page='225', note='VAN 536, retour 7,0 ans, TRI 6,7 % (faux)'),)


class Object:
    INTERFACE = {
        'titre': "Rentabilité d'une action", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'investment', 'l': 'Investissement', 'u': 'monnaie', 'defaut': None},
            {'k': 'annual_savings', 'l': 'Gain annuel net', 'u': 'monnaie/an', 'defaut': None},
            {'k': 'years', 'l': 'Durée', 'u': 'ans', 'defaut': None},
            {'k': 'discount_rate', 'l': "Taux d'actualisation (0,05 = 5 %)", 'u': '', 'defaut': None},
            {'k': 'cash_flows', 'l': "Ou flux nets [année 0, 1, …]", 'u': 'monnaie', 'defaut': None},
            {'k': 'currency', 'l': 'Monnaie (libellé)', 'u': '', 'defaut': ''}],
        'choix': [],
        'resultats': [
            {'k': 'payback', 'l': 'Temps de retour simple', 'u': 'ans'},
            {'k': 'npv', 'l': 'VAN', 'u': 'monnaie'},
            {'k': 'irr_pct', 'l': 'TRI', 'u': '%'},
            {'k': 'message', 'l': 'À retenir', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.investment = self.annual_savings = self.years = self.discount_rate = self.cash_flows = None
        self.currency = ''
        #: flux retenus, année 0 comprise
        self.flows = None
        self.df = []

    def _flux(self):
        simple = {'investissement': self.investment, 'gain annuel': self.annual_savings, 'durée': self.years}
        if self.cash_flows is not None:
            remplis = [k for k, v in simple.items() if v is not None]
            if remplis:
                raise ProjectEconomicsError('flux nets saisis : vider aussi %s, une seule saisie est lue'
                                            % ', '.join(remplis))
            if isinstance(self.cash_flows, (str, dict)) or not hasattr(self.cash_flows, '__iter__'):
                raise ProjectEconomicsError('flux nets : une liste de nombres est attendue')
            try:
                flux = [float(c) for c in self.cash_flows]
            except (TypeError, ValueError):
                raise ProjectEconomicsError('flux nets : valeur manquante ou non numérique') from None
            if len(flux) < 2 or not flux[0] < 0:
                raise ProjectEconomicsError("flux nets : l'année 0 (investissement, négatif) puis au moins une année")
            return flux
        vides = [k for k, v in simple.items() if v is None]
        if vides:
            raise ProjectEconomicsError('donnée manquante : %s' % ', '.join(vides))
        if not (math.isfinite(self.investment) and self.investment > 0):
            raise ProjectEconomicsError('investissement %r : valeur positive attendue' % self.investment)
        if not (math.isfinite(self.annual_savings) and self.annual_savings > 0):
            raise ProjectEconomicsError("gain annuel %r : sans gain positif l'investissement n'est jamais remboursé"
                                        % self.annual_savings)
        if not (1 <= self.years <= MAX_YEARS and int(self.years) == self.years):
            raise ProjectEconomicsError('durée %r : nombre entier de 1 à %d ans attendu' % (self.years, MAX_YEARS))
        return [-self.investment] + [self.annual_savings] * int(self.years)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        self.flows = None
        flux = self._flux()
        if self.discount_rate is None:
            raise ProjectEconomicsError("donnée manquante : taux d'actualisation")
        if not 0 <= self.discount_rate <= 1:
            raise ProjectEconomicsError("taux d'actualisation %r : fraction de 0 à 1 attendue (0,05 pour 5 %%)"
                                        % self.discount_rate)
        self.npv = npv(flux, self.discount_rate)
        van = ' '.join([('%.6g' % self.npv).replace('.', ','), str(self.currency or '')]).strip()
        messages = ['%s au taux choisi (VAN %s).' % ('Rentable' if self.npv > 0 else 'Non rentable', van)]
        annees = len(flux) - 1
        try:
            self.payback = simple_payback(-flux[0], sum(flux[1:]) / annees)
        except ProjectEconomicsError as e:
            messages.append('Pas de temps de retour : %s.' % e)
        try:
            self.irr_pct = 100 * irr(flux)
        except ProjectEconomicsError as e:
            messages.append('Pas de TRI : %s.' % e)
        if self.payback is not None and self.payback > annees:
            messages.append('Investissement non remboursé sur la durée.')
        self.flows = flux
        self.message = ' '.join(messages)
        self.df = build_df(self, {r['l']: getattr(self, r['k']) for r in self.INTERFACE['resultats']})
        return self.df
