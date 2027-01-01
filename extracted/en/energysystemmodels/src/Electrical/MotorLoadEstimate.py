# -*- coding: utf-8 -*-
"""Taux de charge d'un moteur asynchrone en service, estimé par le glissement ou par le courant (audit).

    glissement : charge = (Ns − N) / (Ns − Nn) × (U / Un)²      (tension facultative)
    courant    : charge = (2 I − I0) / (2 In − I0)
    puissance utile = charge × puissance nominale ; rendement = puissance utile / puissance absorbée mesurée

Mesures simples : un tachymètre, ou une pince et un essai à vide. Si le bilan à charge partielle est connu (rendement
nominal, pertes à vide), utiliser ``Electrical.InductionMotor.MotorPartLoad``, qui calcule le rendement au lieu de
l'estimer. Quand les deux jeux de mesures sont saisis, les deux charges sont données ; ``method`` choisit la retenue.

SOURCES (``references()``), pages du PDF : Desai 2015, éq. 11.7 à 11.10, p. 241-242 ; Hughes & Drury 2013, p. 187 :
à glissement donné, le couple varie comme le carré de la tension, d'où la correction (U / Un)².

VALIDATION (test/Reference/test_vb164_mesures_audit.py), calculé / publié :
    Desai, Example 11.1 p. 241 (25 hp, 1 480 tr/min, 18 kW absorbés) : charge 0,800 / 0,8 ; rendement 82,89 / 82,88 % ;
    Desai, Example 11.2 p. 242 (20 hp, 16,5 A, 9,3 A à vide, 24 A) : 61,24 / 61,2 % ;
    Emadi 2005, Table 4.3 p. 104 (50 hp, courants publiés) : 0,711 ; 0,469 ; 0,265 pour 3/4, 1/2 et 1/4 de charge ;
    circuit équivalent de Hughes & Drury (exemple A2.6, ``InductionMotorEquivalentCircuit``), glissement recalculé :
    0,719 ; 0,472 ; 0,246 pour 3/4, 1/2 et 1/4 ; à demi-charge sous 90 % de la tension : 0,481 corrigé, 0,594 sans correction.

LIMITES
* Ordre de grandeur, pour repérer un moteur surdimensionné : jusqu'à 4 points d'écart dans les cas ci-dessus, avec des
  mesures parfaites.
* Glissement : à proscrire sur un moteur REBOBINÉ (Desai p. 241), sa vitesse nominale n'est plus celle de la plaque.
  La vitesse de plaque est arrondie : ``sensibilite_pct`` donne les points de charge perdus par tr/min d'erreur.
* Courant : moteurs d'au moins 7,5 hp (5,6 kW) d'après Desai p. 241. À faible charge, le courant est surtout
  magnétisant : la formule devient peu sensible à la charge.
* Fréquence du réseau égale à la nominale ; pas derrière un variateur.
"""
import math

from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus


class MotorLoadEstimateError(ValueError):
    """Mesure manquante ou incohérente."""


def references():
    """Citations du modèle et de ses cas de validation."""
    from ThermodynamicCycles.References import cite
    return (cite('desai_audit', chapter='11', page='241-242', note='éq. 11.7 à 11.10, Examples 11.1 et 11.2'),
            cite('hughes_drury_2013', page='187 (PDF)', note='couple proportionnel au carré de la tension'),
            cite('emadi_2005', chapter='4', page='104', note='Table 4.3, courants à cinq charges'))


def _positif(nom, valeur, zero=False):
    if valeur is None:
        raise MotorLoadEstimateError('donnée manquante : %s' % nom)
    if not math.isfinite(valeur) or valeur < 0 or (valeur == 0 and not zero):
        raise MotorLoadEstimateError('%s = %r : valeur positive attendue' % (nom, valeur))
    return float(valeur)


class Object:
    INTERFACE = {
        'titre': "Charge d'un moteur en service (audit)", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'P_nominal_kW', 'l': "Puissance nominale à l'arbre", 'u': 'kW', 'defaut': None},
            {'k': 'P_absorbee_kW', 'l': 'Puissance absorbée mesurée (vide = sans rendement)', 'u': 'kW', 'defaut': None},
            {'k': 'N_tr_min', 'l': 'Vitesse mesurée', 'u': 'tr/min', 'defaut': None},
            {'k': 'N_nominal_tr_min', 'l': 'Vitesse nominale (plaque)', 'u': 'tr/min', 'defaut': None},
            {'k': 'N_sync_tr_min', 'l': 'Vitesse de synchronisme', 'u': 'tr/min', 'defaut': None},
            {'k': 'U_V', 'l': 'Tension mesurée (vide = nominale)', 'u': 'V', 'defaut': None},
            {'k': 'U_nominal_V', 'l': 'Tension nominale', 'u': 'V', 'defaut': None},
            {'k': 'I_A', 'l': 'Courant mesuré en charge', 'u': 'A', 'defaut': None},
            {'k': 'I_vide_A', 'l': 'Courant mesuré à vide', 'u': 'A', 'defaut': None},
            {'k': 'I_nominal_A', 'l': 'Courant nominal (plaque)', 'u': 'A', 'defaut': None}],
        'choix': [{'k': 'method', 'l': 'Méthode retenue', 'options': ['glissement', 'courant'], 'defaut': 'glissement'}],
        'resultats': [
            {'k': 'charge_pct', 'l': 'Taux de charge', 'u': '%'},
            {'k': 'P_utile_kW', 'l': "Puissance utile à l'arbre", 'u': 'kW'},
            {'k': 'rendement_pct', 'l': 'Rendement', 'u': '%'},
            {'k': 'pertes_kW', 'l': 'Pertes', 'u': 'kW'},
            {'k': 'glissement_pct', 'l': 'Glissement', 'u': '%'},
            {'k': 'charge_glissement_pct', 'l': 'Charge par le glissement', 'u': '%'},
            {'k': 'charge_courant_pct', 'l': 'Charge par le courant', 'u': '%'},
            {'k': 'sensibilite_pct', 'l': 'Points de charge par tr/min', 'u': '%'},
            {'k': 'message', 'l': 'À retenir', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        for p in self.INTERFACE['parametres']:
            setattr(self, p['k'], p['defaut'])
        self.method = 'glissement'
        self.df = []

    def _par_glissement(self):
        ns = _positif('vitesse de synchronisme', self.N_sync_tr_min)
        nn = _positif('vitesse nominale', self.N_nominal_tr_min)
        n = _positif('vitesse mesurée', self.N_tr_min)
        if nn >= ns:
            raise MotorLoadEstimateError('vitesse nominale %g ≥ vitesse de synchronisme %g tr/min' % (nn, ns))
        if n > ns:
            raise MotorLoadEstimateError('vitesse mesurée %g > vitesse de synchronisme %g tr/min : la machine est '
                                         'entraînée (génératrice), ou la mesure est fausse' % (n, ns))
        if ns - nn > 0.2 * ns:
            raise MotorLoadEstimateError('glissement nominal supérieur à 20 %% : vérifier les vitesses %g et %g tr/min'
                                         % (ns, nn))
        tension = 1.0
        if self.U_V is not None or self.U_nominal_V is not None:
            tension = _positif('tension mesurée', self.U_V) / _positif('tension nominale', self.U_nominal_V)
            if not 0.8 <= tension <= 1.2:
                raise MotorLoadEstimateError('tension mesurée à %.0f %% de la nominale : 80 à 120 %% attendus'
                                             % (100 * tension))
        self.glissement_pct = 100 * (ns - n) / ns
        self.sensibilite_pct = 100 * tension ** 2 / (ns - nn)
        self.charge_glissement_pct = self.sensibilite_pct * (ns - n)

    def _par_courant(self):
        i = _positif('courant mesuré en charge', self.I_A)
        i0 = _positif('courant à vide', self.I_vide_A)
        i_n = _positif('courant nominal', self.I_nominal_A)
        if i0 >= i_n:
            raise MotorLoadEstimateError('courant à vide %g A ≥ courant nominal %g A' % (i0, i_n))
        if i < i0:
            raise MotorLoadEstimateError('courant en charge %g A < courant à vide %g A : mesures incohérentes' % (i, i0))
        self.charge_courant_pct = 100 * (2 * i - i0) / (2 * i_n - i0)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        p_n = _positif('puissance nominale', self.P_nominal_kW)
        calculs = {'glissement': (self._par_glissement, ('N_tr_min', 'N_nominal_tr_min', 'N_sync_tr_min')),
                   'courant': (self._par_courant, ('I_A', 'I_vide_A', 'I_nominal_A'))}
        if self.method not in calculs:
            raise MotorLoadEstimateError('méthode %r inconnue : glissement ou courant' % (self.method,))
        for nom, (calcul, mesures) in calculs.items():
            # l'autre méthode n'est calculée que si ses trois mesures sont là
            if nom == self.method or all(getattr(self, k) is not None for k in mesures):
                calcul()
        self.charge_pct = getattr(self, 'charge_%s_pct' % self.method)
        if self.charge_pct > 200:
            raise MotorLoadEstimateError('charge de %.0f %% : mesures ou plaque à vérifier' % self.charge_pct)
        self.P_utile_kW = p_n * self.charge_pct / 100
        messages = []
        if self.P_absorbee_kW is not None:
            absorbee = _positif('puissance absorbée', self.P_absorbee_kW)
            if absorbee <= self.P_utile_kW:
                raise MotorLoadEstimateError(
                    'puissance absorbée %.4g kW ≤ puissance utile estimée %.4g kW : rendement impossible, estimation de '
                    'charge ou mesure à revoir' % (absorbee, self.P_utile_kW))
            self.rendement_pct = 100 * self.P_utile_kW / absorbee
            self.pertes_kW = absorbee - self.P_utile_kW
        if self.charge_pct > 100:
            messages.append('Moteur en surcharge.')
        elif self.charge_pct < 50:
            messages.append('Moins de 50 % de charge : estimation peu sûre, à confirmer par une mesure de puissance.')
        if self.method == 'courant' and p_n < 5.6:
            messages.append('Moteur de moins de 5,6 kW : méthode du courant déconseillée.')
        self.message = ' '.join(messages) or ('Estimation à quelques points près%s.' % (
            ' ; fausse si le moteur a été rebobiné' if self.method == 'glissement' else ''))
        self.df = build_df(self, {'%s (%s)' % (r['l'], r['u']) if r['u'] else r['l']: getattr(self, r['k'])
                                  for g in ('parametres', 'choix', 'resultats')
                                  for r in ({'u': '', **c} for c in self.INTERFACE[g])})
        return self.df
