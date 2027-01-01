# -*- coding: utf-8 -*-
"""Stockage de glace : taille du groupe froid et du stock, énergie, coût et gain, à partir de 24 charges horaires.

La glace est produite pendant les heures creuses et fondue le reste du jour. À la température de production de glace, le
groupe ne donne plus que la part ``ice_capacity_factor`` de sa puissance nominale P. Bilan d'une journée :

    froid tiré du stock = rendement du stock × part × Σ heures creuses (P − charge de l'heure)

Ce bilan fixe P, selon la stratégie :
* ``sans stockage`` : P = pointe de la charge ;
* ``stockage total`` : le stock fournit toute la charge hors heures creuses, le groupe est alors arrêté ;
* ``partiel, priorité groupe`` : le groupe tourne d'abord, le stock couvre ce qui dépasse P. C'est le plus petit groupe ;
* ``partiel, priorité stock`` : le stock fournit d'abord, au plus (pointe − P) à chaque heure ; le groupe complète.

Une charge présente en heures creuses est servie directement par le groupe, qui ne descend donc jamais sous sa pointe.
L'heure i du profil va de i h à i + 1 h. Le calcul horaire remplace les termes « capacité non utilisée » Qu et Qv que
Beggs laisse à estimer (éq. 13.8 à 13.16) ; il redonne ses formules quand ces termes sont nuls.

VOLUME : ``tank_volume_per_kWh``, 0,023 m³/kWh par défaut, haut de la plage 0,019 à 0,023 des bacs à tubes et fusion
interne, et valeur de la fusion externe ; 0,048 pour la glace en capsules (Krarti p. 277). Masse de glace : chaleur de
fusion de la bibliothèque ``chemicals``.

SOURCES (``references()``), pages du PDF : Beggs 2009, § 13.9, éq. 13.7 à 13.16, p. 282 à 290 ; Krarti 2011, p. 277, 285-287.

VALIDATION (test/Reference/test_vb164_tarifs_et_glace.py), calculé / publié :
    Beggs ex. 13.1 p. 288-290, 5 210 kWh par jour, pointe 620 kW :
        total : 992,4 / 992,4 kW, 5 210 / 5 210 kWh, 59,51 / 59,51 £ par jour ;
        priorité groupe : 341,6 / 341,6 kW, 1 793,6 / 1 793,6 kWh, 83,12 / 83,11 £ (le livre arrondit à 341,6 kW) ;
        priorité stock : 406,6 / 406,6 kW, 2 134,4 / 2 134,4 kWh, 80,77 / 80,77 £ ;
        sans stockage : 95,52 / 95,52 £ ; investissements et retours (0,40 et 16,71 ans) retrouvés ;
    Beggs fig. 13.11 à 13.13 p. 283-285, autre profil, hauteur des barres : groupe 340,1 / 340,2 kW en priorité stock,
        266,7 / 262,1 kW en priorité groupe (la figure ne ferme son bilan de glace qu'à 3 %), glace 619 / 617 kW au total ;
    Krarti ex. 12.1 p. 286-287, pointe effacée de 10 à 15 h : 285,7 / 286 kW, 16 667 / 16 667 $ par an, retour 7,3 / 7,3 ans ;
        500 / 500 kW suffisent.
    Beggs ne donne que le total et la pointe de la journée : le profil horaire du test est choisi, le résultat n'en
    dépend pas tant que chaque heure dépasse la puissance du groupe. Son retour « −4,85 ans » (priorité groupe) n'est pas une durée :
    l'investissement BAISSE de 21 967 £ ; le retour est ici de 0.
    Krarti écrit le prix du stock en $/kW dans l'énoncé et l'applique par kWh : c'est bien un prix par kWh.

LIMITES : une seule journée type, COP constants, un cycle par jour, transfert de chaleur du bac non calculé (vérifier la puissance de
fusion auprès du constructeur) ; pompes à eau glycolée non comptées. ``days`` jours identiques à la journée saisie : une journée
de pointe surestime le gain annuel.
"""
import math

import pandas as pd
from scipy.optimize import brentq

from Facture.ProjectEconomics import simple_payback
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

SANS, TOTAL, GROUPE, STOCK = STRATEGIES = (
    'sans stockage', 'stockage total', 'partiel, priorité groupe', 'partiel, priorité stock')


class IceStorageStrategyError(ValueError):
    """Donnée manquante ou incohérente."""


def references():
    """Citations du modèle et de ses cas de validation."""
    from ThermodynamicCycles.References import cite
    return (cite('beggs_2009', chapter='13', page='282-290 (PDF)', note='éq. 13.7 à 13.16, Example 13.1, fig. 13.11 à 13.13'),
            cite('krarti_2011', chapter='12', page='277 et 285-287 (PDF)', note='volume des bacs, éq. 12.2 et 12.3, Example 12.1'))


def _nombre(nom, valeur, mini=0.0, maxi=math.inf, strict=True):
    if valeur is None:
        raise IceStorageStrategyError('donnée manquante : %s' % nom)
    if isinstance(valeur, (str, list, tuple, dict)):
        raise IceStorageStrategyError('%s = %r : un seul nombre attendu' % (nom, valeur))
    if not math.isfinite(valeur) or valeur > maxi or valeur < mini or (strict and valeur == mini):
        raise IceStorageStrategyError('%s = %r : valeur %s %g%s attendue' % (
            nom, valeur, 'supérieure à' if strict else 'au moins égale à', mini,
            '' if maxi == math.inf else ' et au plus %g' % maxi))
    return float(valeur)


def latent_heat_ice():
    """Chaleur de fusion de l'eau, en kWh/kg (bibliothèque ``chemicals``)."""
    from chemicals import Hfus, MW
    eau = '7732-18-5'
    return Hfus(eau) / MW(eau) / 3600        # J/mol / (g/mol) = kJ/kg


class Object:
    INTERFACE = {
        'titre': 'Stockage de glace', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'load_profile', 'l': 'Charge froide horaire (liste de 24)', 'u': 'kW', 'defaut': None},
            {'k': 'offpeak_start', 'l': 'Début des heures creuses', 'u': 'h', 'defaut': None},
            {'k': 'offpeak_end', 'l': 'Fin des heures creuses', 'u': 'h', 'defaut': None},
            {'k': 'COP_direct', 'l': 'COP en froid direct', 'u': '', 'defaut': None},
            {'k': 'COP_ice', 'l': 'COP en production de glace', 'u': '', 'defaut': None},
            {'k': 'ice_capacity_factor', 'l': 'Part de la puissance nominale en glace', 'u': '', 'defaut': None},
            {'k': 'storage_efficiency', 'l': 'Rendement du stock (1 = sans perte)', 'u': '', 'defaut': 1.0},
            {'k': 'tank_volume_per_kWh', 'l': 'Volume du bac', 'u': 'm³/kWh', 'defaut': 0.023},
            {'k': 'price_peak', 'l': "Prix de l'électricité, heures pleines", 'u': 'monnaie/kWh', 'defaut': None},
            {'k': 'price_offpeak', 'l': "Prix de l'électricité, heures creuses", 'u': 'monnaie/kWh', 'defaut': None},
            {'k': 'demand_price', 'l': 'Prime sur la pointe en heures pleines', 'u': 'monnaie/kW/an', 'defaut': 0.0},
            {'k': 'days', 'l': 'Jours identiques par an', 'u': 'j', 'defaut': None},
            {'k': 'chiller_cost', 'l': 'Prix du groupe (vide = non compté)', 'u': 'monnaie/kW', 'defaut': None},
            {'k': 'storage_cost', 'l': 'Prix du stock (vide = non compté)', 'u': 'monnaie/kWh', 'defaut': None},
            {'k': 'currency', 'l': 'Monnaie (libellé)', 'u': '', 'defaut': ''}],
        'choix': [{'k': 'strategy', 'l': 'Stratégie', 'options': [
            'sans stockage', 'stockage total', 'partiel, priorité groupe', 'partiel, priorité stock'],
            'defaut': 'partiel, priorité groupe'}],
        'resultats': [
            {'k': 'daily_load', 'l': 'Charge froide du jour', 'u': 'kWh'},
            {'k': 'peak_load', 'l': 'Pointe de la charge', 'u': 'kW'},
            {'k': 'chiller_kW', 'l': 'Puissance nominale du groupe', 'u': 'kW'},
            {'k': 'storage_kWh', 'l': 'Capacité du stock', 'u': 'kWh'},
            {'k': 'tank_volume', 'l': 'Volume du bac', 'u': 'm³'},
            {'k': 'ice_mass', 'l': 'Masse de glace', 'u': 'kg'},
            {'k': 'electricity_peak', 'l': 'Électricité, heures pleines', 'u': 'kWh/j'},
            {'k': 'electricity_offpeak', 'l': 'Électricité, heures creuses', 'u': 'kWh/j'},
            {'k': 'peak_power', 'l': 'Pointe électrique en heures pleines', 'u': 'kW'},
            {'k': 'daily_cost', 'l': 'Coût du jour', 'u': 'monnaie/j'},
            {'k': 'daily_gain', 'l': 'Gain du jour / sans stockage', 'u': 'monnaie/j'},
            {'k': 'annual_gain', 'l': 'Gain annuel, prime comprise', 'u': 'monnaie/an'},
            {'k': 'investment', 'l': 'Investissement', 'u': 'monnaie'},
            {'k': 'extra_investment', 'l': 'Écart / sans stockage', 'u': 'monnaie'},
            {'k': 'payback', 'l': 'Temps de retour simple', 'u': 'ans'},
            {'k': 'message', 'l': 'À retenir', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        for p in self.INTERFACE['parametres'] + self.INTERFACE['choix']:
            setattr(self, p['k'], p['defaut'])
        for r in self.INTERFACE['resultats']:
            setattr(self, r['k'], None)
        self.df = []
        #: heure par heure pour la stratégie choisie, et les quatre stratégies côte à côte (DataFrame)
        self.schedule = self.comparison = None

    # ------------------------------------------------------------ données
    def _lire(self):
        if self.load_profile is None:
            raise IceStorageStrategyError('donnée manquante : charge froide horaire')
        profil = self.load_profile.tolist() if hasattr(self.load_profile, 'tolist') else self.load_profile
        if not isinstance(profil, (list, tuple)) or len(profil) != 24:
            raise IceStorageStrategyError('charge froide horaire : 24 valeurs attendues, de 0 h à 24 h')
        charge = [_nombre('charge de %d h' % i, q, strict=False) for i, q in enumerate(profil)]
        if not sum(charge):
            raise IceStorageStrategyError('charge froide nulle toute la journée')
        bornes = []
        for nom, h in (('début des heures creuses', self.offpeak_start), ('fin des heures creuses', self.offpeak_end)):
            h = _nombre(nom, h, maxi=24, strict=False)
            if h != int(h):
                raise IceStorageStrategyError('%s = %g : heure entière attendue' % (nom, h))
            bornes.append(int(h) % 24)
        debut, fin = bornes
        if debut == fin:
            raise IceStorageStrategyError('heures creuses : début et fin identiques')
        creuse = [(debut <= i < fin) if debut < fin else (i >= debut or i < fin) for i in range(24)]
        return charge, creuse

    # ------------------------------------------------------------ une stratégie
    def _strategie(self, nom, charge, creuse):
        """Puissance nominale et marche horaire : (P, froid direct, glace produite, froid tiré du stock)."""
        jour = [0.0 if c else q for q, c in zip(charge, creuse)]
        nuit = [q for q, c in zip(charge, creuse) if c]
        if nom == SANS:
            return max(charge), list(charge), [0.0] * 24, [0.0] * 24
        part = _nombre('part de la puissance en production de glace', self.ice_capacity_factor, maxi=1.0)
        rendement = _nombre('rendement du stock', self.storage_efficiency, maxi=1.0)

        def tire(P):
            if nom == TOTAL:
                return jour
            if nom == GROUPE:
                return [max(0.0, q - P) for q in jour]
            return [min(q, max(0.0, max(jour) - P)) for q in jour]

        def ecart(P):
            """Froid que le stock peut recevoir moins froid qu'il doit rendre ; croissant avec P."""
            return rendement * part * sum(P - q for q in nuit) - sum(tire(P))

        bas = max(nuit)                       # la charge des heures creuses est servie en direct
        haut = bas + sum(jour) / (rendement * part * len(nuit))        # stockage total : majorant des trois cas
        if ecart(bas) >= 0:
            P = bas
        elif nom == TOTAL:
            P = bas + -ecart(bas) / (rendement * part * len(nuit))
        else:
            P = brentq(ecart, bas, haut, xtol=1e-10, rtol=1e-14)
        stock = tire(P)
        a_produire, libre = sum(stock) / rendement, sum(P - q for q in nuit)
        glace = [a_produire * (P - q) / libre if c and libre else 0.0 for q, c in zip(charge, creuse)]
        return P, [q - s for q, s in zip(charge, stock)], glace, stock

    def _bilan(self, nom, charge, creuse):
        P, direct, glace, stock = self._strategie(nom, charge, creuse)
        cop = _nombre('COP en froid direct', self.COP_direct, maxi=30)
        cop_glace = _nombre('COP en production de glace', self.COP_ice, maxi=30) if any(glace) else 1.0
        elec = [d / cop + g / cop_glace for d, g in zip(direct, glace)]
        pleines = [e for e, c in zip(elec, creuse) if not c]
        r = {'chiller_kW': P, 'storage_kWh': sum(stock), 'electricity_peak': sum(pleines),
             'electricity_offpeak': sum(elec) - sum(pleines), 'peak_power': max(pleines)}
        r['tank_volume'] = r['storage_kWh'] * _nombre('volume du bac par kWh', self.tank_volume_per_kWh)
        r['ice_mass'] = r['storage_kWh'] / latent_heat_ice()
        r['daily_cost'] = r['investment'] = None
        if self.price_peak is not None or self.price_offpeak is not None:
            r['daily_cost'] = r['electricity_peak'] * _nombre('prix en heures pleines', self.price_peak, strict=False) \
                + r['electricity_offpeak'] * _nombre('prix en heures creuses', self.price_offpeak, strict=False)
        if self.chiller_cost is not None or self.storage_cost is not None:
            r['investment'] = P * _nombre('prix du groupe', self.chiller_cost or 0.0, strict=False) \
                + r['storage_kWh'] * _nombre('prix du stock', self.storage_cost or 0.0, strict=False)
        return r, (direct, glace, stock, elec)

    def _comparer(self, r, reference):
        """Ajoute à ``r`` le gain et le retour par rapport au groupe sans stockage."""
        r['daily_gain'] = r['annual_gain'] = r['extra_investment'] = r['payback'] = None
        if r['daily_cost'] is not None:
            r['daily_gain'] = reference['daily_cost'] - r['daily_cost']
            if self.days is not None:
                r['annual_gain'] = r['daily_gain'] * _nombre('jours par an', self.days, maxi=366) + _nombre(
                    'prime sur la pointe', self.demand_price, strict=False) * (reference['peak_power'] - r['peak_power'])
        if r['investment'] is not None:
            r['extra_investment'] = r['investment'] - reference['investment']
            if r['annual_gain'] is not None and r['annual_gain'] > 0:
                r['payback'] = simple_payback(max(r['extra_investment'], 0.0), r['annual_gain'])
        return r

    def _message(self, r):
        if self.strategy == SANS:
            return 'Référence : le groupe suit la charge.'
        textes = []
        if r['extra_investment'] is not None and r['extra_investment'] <= 0 and (r['annual_gain'] or 0) > 0:
            textes.append('Moins cher à installer et à exploiter que le groupe seul.')
        if r['daily_gain'] is not None and r['daily_gain'] <= 0:
            textes.append("Aucun gain sur l'énergie : l'écart de prix ne compense pas la baisse du COP.")
        if self.demand_price and r['annual_gain'] is None:
            textes.append('Prime sur la pointe non comptée : il faut les prix du kWh et les jours par an.')
        if r['chiller_kW'] > self.peak_load:
            textes.append('Groupe plus gros que sans stockage : heures creuses trop courtes.')
        return ' '.join(textes) or 'Vérifier la puissance de fusion du bac auprès du constructeur.'

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        self.schedule = self.comparison = None
        if self.strategy not in STRATEGIES:
            raise IceStorageStrategyError('stratégie : %r inconnue (%s)' % (self.strategy, ' ; '.join(STRATEGIES)))
        charge, creuse = self._lire()
        self.daily_load, self.peak_load = sum(charge), max(charge)
        bilans = {nom: self._bilan(nom, charge, creuse) for nom in STRATEGIES}
        reference = bilans[SANS][0]
        for r, _ in bilans.values():
            self._comparer(r, reference)
        choisi, (direct, glace, stock, elec) = bilans[self.strategy]
        for k, v in choisi.items():
            setattr(self, k, v)
        self.message = self._message(choisi)
        self.schedule = pd.DataFrame({
            'heures creuses': creuse, 'charge (kW)': charge, 'groupe, froid direct (kW)': direct,
            'groupe, glace (kW)': glace, 'stock (kW)': stock, 'électricité (kW)': elec},
            index=pd.RangeIndex(24, name='heure'))
        libelles = {r['k']: '%s (%s)' % (r['l'], r['u']) for r in self.INTERFACE['resultats'] if r['u']}
        self.comparison = pd.DataFrame({nom: {libelles[k]: v for k, v in r.items()} for nom, (r, _) in bilans.items()})
        self.df = build_df(self, {'%s (%s)' % (r['l'], r['u']) if r['u'] else r['l']: getattr(self, r['k'])
                                  for g in ('parametres', 'choix', 'resultats')
                                  for r in ({'u': '', **c} for c in self.INTERFACE[g])})
        return self.df
