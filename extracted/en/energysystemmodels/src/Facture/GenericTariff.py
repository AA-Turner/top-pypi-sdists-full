# -*- coding: utf-8 -*-
"""Facture d'électricité générique : énergie, prime de puissance, facteur de puissance, taxe ; facteur de charge, économie.

    total = (abonnement + énergie + prime de puissance + énergie réactive) × (1 + taxe)

ÉNERGIE, trois saisies : un prix unique ; des TRANCHES (``energy_blocks`` : largeur de chaque tranche, la dernière est
sans limite, donc un prix de plus que de largeurs) ; des POSTES horaires (``energy_kWh`` est une liste, un prix par
poste). ``energy_adder`` s'ajoute à chaque kWh (ajustement de combustible, contribution au kWh).

PUISSANCE FACTURÉE = la plus grande de trois valeurs : pointe du mois corrigée du facteur de puissance, part
``ratchet_fraction`` d'une pointe antérieure (déjà corrigée), puissance minimale du contrat. Prix unique ou tranches.

FACTEUR DE PUISSANCE (cos φ), au choix :
* ``aucune`` : non facturé ;
* ``kVA`` : la prime porte sur les kVA = kW / cos φ ;
* ``seuil`` : kW × cos φ de référence / cos φ, seulement si le cos φ est sous la référence ;
* ``kvar`` : prix par kvar au-delà d'une part de la puissance facturée.

FACTEUR DE CHARGE = kWh / (kW de pointe × heures) ; il ne dépasse jamais 1.

SECONDE SITUATION : ``energy_after``, ``demand_after``, ``power_factor_after``, ``previous_peak_after`` ; un champ vide
reste inchangé, au même tarif. Pour comparer deux tarifs, calculer deux factures.

SOURCES (``references()``), pages du PDF : Capehart 2008, p. 113 à 122 et 132 à 136 ; Thumann 2013, p. 27-28 ;
Krarti 2011, éq. (2.1) p. 48 et Examples 2.1 à 2.8, 2.10 et 2.11, p. 48 à 63.

VALIDATION (test/Reference/test_vb164_tarifs_et_glace.py), calculé / publié :
    Capehart ex. 3-1 p. 121, 250 kW, cos φ 0,75, pointe antérieure 500 kW : 266,7 puis 325 kW facturés ; 7 409,26 / 7 409,26 € ;
    Capehart ex. 3-2 p. 132, 12 mois : prime 18 385,38 / 18 385,38 € ; 7,02 € par kW taxe comprise ;
    Capehart ex. 3-3 p. 136, 400 kW de trop pendant une demi-heure : 2 816,60 puis 12 355,20, soit 15 171,80 / 15 171,80 € ;
    Krarti ex. 2.1 à 2.3 p. 48-50 : 9 950 ; 11 750 ; 13 375 $, à l'identique ; cos φ relevé : 2 000 / 2 000 $ ;
    Krarti ex. 2.5 à 2.7 p. 53-55, tranches et postes : 96,76 / 96,76 ; 9 344,50 / 9 344,50 ; 211,15 / 211,15 $ ;
    Krarti ex. 2.8 p. 58 : 65 684,05 / 65 684,05 $ ; ex. 2.11 p. 63 (gaz, mêmes règles) : 56 305,60 / 56 305,60 $ ;
    Thumann SIM 2-1 p. 27 : facteur de charge 0,556 / 0,55 pour 2 000 kW.
ERREURS DES LIVRES :
    Thumann p. 27 : l'énoncé écrit 200 kW, le corrigé p. 28 calcule avec 2 000. À 200 kW le facteur vaudrait 5,6 : refusé ici ;
    Krarti ex. 2.4 p. 51 : l'énoncé écarte la clause de facteur de puissance, le corrigé garde les 400 kW qui en viennent.
        Sans elle (300 kW), l'économie est de 1 550 $, pas de 2 050 ;
    Krarti ex. 2.8 p. 58 : 958 960 kWh à 0,0264 font 25 316,54 $ ; le livre recopie 26 037,55, l'énergie de l'autre facture.
        La facture de référence vaut 61 688,04 $, pas 62 409,05 ;
    Krarti ex. 2.10 p. 63 : 4 % de 49,22 $ font 1,97 $, pas 8,05 ; total 51,19 $, pas 57,27.

Aucun prix, seuil ni taux n'a de valeur par défaut autre que zéro : ils viennent du contrat. Les tarifs réglementés
d'un pays ont leurs propres classes (``TURPE``, ``SONALGAZ_Elec``).

LIMITES : une seule taxe, sur le total ; pas de facture minimale, de dépassement de puissance souscrite ni de prix horaire.
"""
import math

from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

REGLES = ('aucune', 'kVA', 'seuil', 'kvar')


class GenericTariffError(ValueError):
    """Donnée manquante ou incohérente."""


def references():
    """Citations du modèle et de ses cas de validation."""
    from ThermodynamicCycles.References import cite
    return (cite('capehart_2008', chapter='3', page='113-122 et 132-136 (PDF)', note='Examples 3-1, 3-2 et 3-3'),
            cite('thumann_2013', chapter='2', page='27-28 (PDF)', note='SIM 2-1, facteur de charge'),
            cite('krarti_2011', chapter='2', page='48-63 (PDF)', note='éq. 2.1, Examples 2.1 à 2.8, 2.10 et 2.11'))


def _nombre(nom, valeur, mini=0.0, maxi=math.inf, strict=False):
    if valeur is None:
        raise GenericTariffError('donnée manquante : %s' % nom)
    if isinstance(valeur, (str, list, tuple, dict)):
        raise GenericTariffError('%s = %r : un seul nombre attendu' % (nom, valeur))
    if not math.isfinite(valeur) or valeur > maxi or valeur < mini or (strict and valeur == mini):
        raise GenericTariffError('%s = %r : valeur %s %g%s attendue' % (
            nom, valeur, 'supérieure à' if strict else 'au moins égale à', mini,
            '' if maxi == math.inf else ' et au plus %g' % maxi))
    return float(valeur)


def _liste(valeur):
    return isinstance(valeur, (list, tuple))


def block_charge(quantity, prices, blocks=None, name='énergie'):
    """Montant d'une quantité : prix unique, tranches (``blocks`` : largeurs) ou postes (``quantity`` est une liste)."""
    if _liste(quantity):
        if blocks:
            raise GenericTariffError('%s : tranches et postes saisis ensemble, garder une seule forme' % name)
        if not _liste(prices) or len(prices) != len(quantity) or not quantity:
            raise GenericTariffError('%s par postes : un prix par poste attendu (%d poste(s))' % (name, len(quantity)))
        return sum(_nombre('%s, poste %d' % (name, i + 1), q) * _nombre('%s, prix du poste %d' % (name, i + 1), p)
                   for i, (q, p) in enumerate(zip(quantity, prices)))
    reste = _nombre(name, quantity)
    if not _liste(prices):
        if blocks:
            raise GenericTariffError('%s : tranches saisies avec un seul prix' % name)
        return reste * _nombre('prix (%s)' % name, prices)
    if not _liste(blocks) or len(prices) != len(blocks) + 1:
        raise GenericTariffError('%s par tranches : %d prix demandent %d largeur(s), la dernière tranche est sans limite'
                                 % (name, len(prices), max(len(prices) - 1, 0)))
    montant = 0.0
    for i, prix in enumerate(prices):
        largeur = _nombre('%s, largeur de la tranche %d' % (name, i + 1), blocks[i], strict=True) \
            if i < len(blocks) else math.inf
        part = min(reste, largeur)
        montant += part * _nombre('%s, prix de la tranche %d' % (name, i + 1), prix)
        reste -= part
    return montant


class Object:
    INTERFACE = {
        'titre': "Facture d'électricité générique", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'energy_kWh', 'l': 'Énergie (nombre, ou liste par poste)', 'u': 'kWh', 'defaut': None},
            {'k': 'energy_price', 'l': "Prix de l'énergie (nombre ou liste)", 'u': 'monnaie/kWh', 'defaut': None},
            {'k': 'energy_blocks', 'l': "Largeur des tranches d'énergie (liste)", 'u': 'kWh', 'defaut': None},
            {'k': 'energy_adder', 'l': 'Ajustement par kWh', 'u': 'monnaie/kWh', 'defaut': 0.0},
            {'k': 'demand_kW', 'l': 'Puissance de pointe mesurée', 'u': 'kW', 'defaut': None},
            {'k': 'demand_price', 'l': 'Prime de puissance (nombre ou liste)', 'u': 'monnaie/kW', 'defaut': None},
            {'k': 'demand_blocks', 'l': 'Largeur des tranches de puissance (liste)', 'u': 'kW', 'defaut': None},
            {'k': 'previous_peak_kW', 'l': 'Pointe antérieure, déjà corrigée', 'u': 'kW', 'defaut': None},
            {'k': 'ratchet_fraction', 'l': 'Part de la pointe antérieure facturée (0 à 1)', 'u': '', 'defaut': None},
            {'k': 'minimum_demand_kW', 'l': 'Puissance minimale du contrat', 'u': 'kW', 'defaut': 0.0},
            {'k': 'power_factor', 'l': 'Facteur de puissance (cos φ)', 'u': '', 'defaut': None},
            {'k': 'power_factor_reference', 'l': 'Seuil : cos φ de référence', 'u': '', 'defaut': None},
            {'k': 'reactive_kvar', 'l': 'kvar : puissance réactive (vide = par cos φ)', 'u': 'kvar', 'defaut': None},
            {'k': 'reactive_price', 'l': 'kvar : prix', 'u': 'monnaie/kvar', 'defaut': None},
            {'k': 'reactive_free_fraction', 'l': 'kvar : franchise, part des kW facturés', 'u': '', 'defaut': 0.0},
            {'k': 'fixed_charge', 'l': 'Abonnement', 'u': 'monnaie', 'defaut': 0.0},
            {'k': 'tax_pct', 'l': 'Taxe sur le total', 'u': '%', 'defaut': 0.0},
            {'k': 'hours', 'l': 'Heures de la période (facteur de charge)', 'u': 'h', 'defaut': None},
            {'k': 'periods', 'l': 'Nombre de périodes identiques', 'u': '', 'defaut': 1.0},
            {'k': 'energy_after', 'l': 'Après : énergie (vide = inchangée)', 'u': 'kWh', 'defaut': None},
            {'k': 'demand_after', 'l': 'Après : puissance de pointe', 'u': 'kW', 'defaut': None},
            {'k': 'power_factor_after', 'l': 'Après : cos φ', 'u': '', 'defaut': None},
            {'k': 'previous_peak_after', 'l': 'Après : pointe antérieure', 'u': 'kW', 'defaut': None},
            {'k': 'currency', 'l': 'Monnaie (libellé)', 'u': '', 'defaut': ''}],
        'choix': [{'k': 'power_factor_rule', 'l': 'Facturation du facteur de puissance',
                   'options': ['aucune', 'kVA', 'seuil', 'kvar'], 'defaut': 'aucune'}],
        'resultats': [
            {'k': 'billed_demand', 'l': 'Puissance facturée', 'u': 'kW ou kVA'},
            {'k': 'energy_charge', 'l': 'Énergie, ajustement compris', 'u': 'monnaie'},
            {'k': 'demand_charge', 'l': 'Prime de puissance', 'u': 'monnaie'},
            {'k': 'reactive_charge', 'l': 'Énergie réactive', 'u': 'monnaie'},
            {'k': 'tax', 'l': 'Taxe', 'u': 'monnaie'},
            {'k': 'total', 'l': 'Total de la période', 'u': 'monnaie'},
            {'k': 'average_price', 'l': 'Prix moyen du kWh', 'u': 'monnaie/kWh'},
            {'k': 'power_factor_cost', 'l': 'Dû au facteur de puissance, taxe comprise', 'u': 'monnaie'},
            {'k': 'load_factor', 'l': 'Facteur de charge', 'u': ''},
            {'k': 'total_all_periods', 'l': 'Total de toutes les périodes', 'u': 'monnaie'},
            {'k': 'total_after', 'l': 'Total après', 'u': 'monnaie'},
            {'k': 'load_factor_after', 'l': 'Facteur de charge après', 'u': ''},
            {'k': 'savings', 'l': 'Économie par période', 'u': 'monnaie'},
            {'k': 'savings_pct', 'l': 'Économie', 'u': '%'},
            {'k': 'savings_all_periods', 'l': 'Économie de toutes les périodes', 'u': 'monnaie'},
            {'k': 'message', 'l': 'À retenir', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        for p in self.INTERFACE['parametres'] + self.INTERFACE['choix']:
            setattr(self, p['k'], p['defaut'])
        self.df = []

    # ------------------------------------------------------------ termes
    def _plancher(self, pointe_anterieure):
        """Puissance facturée au minimum : pointe antérieure et contrat."""
        mini = _nombre('puissance minimale du contrat', self.minimum_demand_kW)
        if self.ratchet_fraction is None and pointe_anterieure is None:
            return mini
        return max(mini, _nombre('part de la pointe antérieure', self.ratchet_fraction, maxi=1.0)
                   * _nombre('pointe antérieure', pointe_anterieure))

    def _puissance(self, kW, cos_phi, pointe_anterieure, reactif):
        """(puissance facturée, prime, montant réactif, plancher atteint)."""
        regle = self.power_factor_rule
        corrigee = kW
        if regle in ('kVA', 'seuil'):
            cos_phi = _nombre('facteur de puissance', cos_phi, maxi=1.0, strict=True)
            if regle == 'kVA':
                corrigee = kW / cos_phi
            else:
                corrigee = kW * max(1.0, _nombre('cos φ de référence', self.power_factor_reference, maxi=1.0,
                                                 strict=True) / cos_phi)
        plancher = self._plancher(pointe_anterieure)
        facturee = max(corrigee, plancher)
        montant_reactif = 0.0
        if regle == 'kvar':
            if reactif is None:
                cos_phi = _nombre('facteur de puissance (ou puissance réactive)', cos_phi, maxi=1.0, strict=True)
                reactif = kW * math.sqrt(1 / cos_phi ** 2 - 1)
            franchise = _nombre('franchise de réactif', self.reactive_free_fraction) * facturee
            montant_reactif = max(0.0, _nombre('puissance réactive', reactif) - franchise) \
                * _nombre('prix du kvar', self.reactive_price)
        return facturee, block_charge(facturee, self.demand_price, self.demand_blocks, 'puissance'), montant_reactif, \
            plancher > corrigee

    def _facture(self, energie, kW, cos_phi, pointe_anterieure, reactif):
        """Tous les termes d'une situation."""
        f = {'kWh': sum(_nombre('énergie, poste %d' % (i + 1), e) for i, e in enumerate(energie)) if _liste(energie)
             else _nombre('énergie', energie)}
        f['energie'] = block_charge(energie, self.energy_price, self.energy_blocks) \
            + f['kWh'] * _nombre('ajustement par kWh', self.energy_adder, mini=-math.inf)
        f['facturee'], f['prime'], f['reactif'], f['plancher'] = None, 0.0, 0.0, False
        prime_neutre = 0.0
        if kW is not None:
            kW = _nombre('puissance de pointe', kW)
        if self.demand_price is not None:
            kW = _nombre('puissance de pointe', kW)
            f['facturee'], f['prime'], f['reactif'], f['plancher'] = self._puissance(
                kW, cos_phi, pointe_anterieure, reactif)
            # même facture sans pénalité : cos φ de 1, réactif nul
            prime_neutre = self._puissance(kW, 1.0, pointe_anterieure, 0.0)[1]
        elif self.power_factor_rule != 'aucune':
            raise GenericTariffError('facteur de puissance facturé : la prime de puissance manque')
        taxe = _nombre('taxe', self.tax_pct, maxi=1000.0) / 100
        hors_taxe = _nombre('abonnement', self.fixed_charge) + f['energie'] + f['prime'] + f['reactif']
        f['taxe'], f['total'] = taxe * hors_taxe, (1 + taxe) * hors_taxe
        f['cos_phi'] = (1 + taxe) * (f['prime'] + f['reactif'] - prime_neutre)
        f['charge'] = None
        if self.hours is not None:
            heures = _nombre('heures de la période', self.hours, strict=True, maxi=8784)
            f['charge'] = f['kWh'] / (_nombre('puissance de pointe', kW, strict=True) * heures)
            if f['charge'] > 1 + 1e-9:
                raise GenericTariffError(
                    "facteur de charge %.3g, supérieur à 1 : %g kW pendant %g h ne donnent que %g kWh ; vérifier l'énergie, "
                    'la pointe et les heures' % (f['charge'], kW, heures, kW * heures))
        return f

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        if self.power_factor_rule not in REGLES:
            raise GenericTariffError('facturation du facteur de puissance : %r inconnue (%s)' % (
                self.power_factor_rule, ', '.join(REGLES)))
        periodes = _nombre('nombre de périodes', self.periods, strict=True)
        f = self._facture(self.energy_kWh, self.demand_kW, self.power_factor, self.previous_peak_kW, self.reactive_kvar)
        self.billed_demand, self.energy_charge, self.demand_charge = f['facturee'], f['energie'], f['prime']
        self.reactive_charge, self.tax, self.total = f['reactif'], f['taxe'], f['total']
        self.average_price = f['total'] / f['kWh'] if f['kWh'] else None
        self.power_factor_cost, self.load_factor = f['cos_phi'], f['charge']
        self.total_all_periods = periodes * f['total']
        messages = []
        if self.power_factor_rule == 'aucune' and (self.power_factor is not None or self.power_factor_after is not None):
            messages.append('Facteur de puissance saisi mais non facturé : choisir une règle.')
        if self.demand_price is None and (self.demand_after is not None or (
                self.demand_kW is not None and self.hours is None)):
            messages.append("Puissance saisie sans prime de puissance : elle n'est pas facturée.")
        if f['plancher']:
            messages.append('Le minimum facturé (pointe antérieure ou contrat) dépasse la pointe du mois.')
        elif f['cos_phi'] > 0:
            messages.append('Le facteur de puissance augmente la facture.')
        apres = (self.energy_after, self.demand_after, self.power_factor_after, self.previous_peak_after)
        if any(v is not None for v in apres):
            energie, kW, cos_phi, pointe = (a if a is not None else b for a, b in zip(
                apres, (self.energy_kWh, self.demand_kW, self.power_factor, self.previous_peak_kW)))
            if self.reactive_kvar is not None and (self.demand_after is not None or self.power_factor_after is not None):
                if self.power_factor_after is None:
                    raise GenericTariffError('puissance réactive saisie : donner le cos φ après pour la recalculer')
                reactif = None
            else:
                reactif = self.reactive_kvar
            g = self._facture(energie, kW, cos_phi, pointe, reactif)
            self.total_after, self.load_factor_after = g['total'], g['charge']
            self.savings = f['total'] - g['total']
            self.savings_pct = 100 * self.savings / f['total'] if f['total'] else None
            self.savings_all_periods = periodes * self.savings
            if self.savings < 0:
                messages.append('La seconde situation coûte plus cher.')
            elif g['plancher'] and not f['plancher']:
                messages.append('Après : le minimum facturé limite le gain sur la puissance.')
        self.message = ' '.join(messages) or 'Facture calculée.'
        self.df = build_df(self, {'%s (%s)' % (r['l'], r['u']) if r['u'] else r['l']: getattr(self, r['k'])
                                  for g in ('parametres', 'choix', 'resultats')
                                  for r in ({'u': '', **c} for c in self.INTERFACE[g])})
        return self.df
