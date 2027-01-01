# -*- coding: utf-8 -*-
"""Adapter une pompe centrifuge à un point demandé : vitesse ou rognage de la roue (DESIGN).

Données : courbe H(Q) à la vitesse ``N_ref`` et au diamètre ``D_ref``, point demandé (``Q_req``, ``H_req``).

    1. point de fonctionnement sans réglage : courbe de la pompe et réseau
       H = H_static + (H_req - H_static)(Q/Q_req)^n ;
    2. point homologue du point demandé, sur la courbe fournie : Q1^2/H1 = Q_req^2/H_req ;
    3. rapport r = Q_req/Q1 : vitesse N = r N_ref, ou diamètre D = r D_ref ;
    4. rendement lu au point homologue, puissance à l'arbre au point demandé.

Diviser le débit demandé par le débit NOMINAL (r = Q_req/Q_nominal) est faux : la roue est trop rognée.

ROGNAGE. Les lois de similitude enlèvent trop de métal (Karassik, p. 2.133 ; Volk, p. 123). ``correction`` :
    'stepanoff'  métal enlevé = 0,89 x métal calculé, roue radiale (Karassik, fig. 14 et table 5, p. 2.136-2.137)
    'rutschi'    métal enlevé = ``k_rutschi`` x métal calculé (fig. 15 ; 0,6 à ns = 1953)
    'aucune'     similitude seule (Rishel)
Domaine : 10 à 20 % du diamètre, rarement plus (Karassik, p. 2.133 ; Badr et Ahmed, p. 122). Au-delà de
``trim_max`` (20 %) le calcul est refusé ; de 10 à 20 %, ``trim_status`` vaut 'important'. Rogner en deux passes au
moins, avec un essai après chacune (Karassik, p. 2.133).
``N_motor`` : vitesse du moteur si elle diffère de celle de la courbe ; le rognage fournit le reste.

SOURCES (``references()``) : Rishel et al. 2006, § 9.3.1, 10.4 et 29.3 ; Karassik et al. 2008, § 2.1.3 ; Volk 2005,
ch. 2 § VIII ; Badr et Ahmed 2015, § 3.8.5.

VALIDATION (test/Reference/test_vb103_pump_selection.py), calculé / publié
    Rishel, p. 602-604 (800 gal/min, 85 ft) : homologue 886 / 889 gal/min et 104 / 105 ft ; roue 9,03 / 9,0 in ;
        vitesse 1598 / 1593 tr/min.
    Rishel, p. 282 (500 gal/min, 50 ft) : homologue 558 / 561 gal/min et 62,4 / 63 ft ; rendement 0,82 / 0,83.
    Karassik, p. 2.133-2.137 : 3709 / 3709 gal/min, 215,5 / 215,5 hp ; roue 15,12 / 15 1/8 in, corrigée
        15,26 / 15,25 in (Stepanoff) et 15,60 / 15,60 in (Rütschi).
    Volk, fig. 2.7 (courbes Goulds) : vitesse 2013 / 2000 tr/min (p. 125) ; roue pour 2000 gal/min et 150 ft
        (p. 153) 13,35 / 13 3/8 in avec Stepanoff, 13,14 in sans correction.
    Rishel, p. 252 (table 9.1) : courbe de réseau à 0,1 ft près.
    Desai 2015, p. 265 à 272 du PDF (test/Reference/test_vb164_desai_electricite.py), similitude seule : 12.A.1, 2900 / 2900 tr/min
        et 15,07 / 15,07 kW ; 12.A.2, 9,00 / 9 in et 5,75 / 5,75 kW ; 12.A.4, 12,04 / 12 in (arrondi) et 76,4 / 75,56 kW.

ÉCARTS À LA SOURCE
    Rishel, p. 282, divise l'homologue par 600 gal/min au lieu de diviser 500 par l'homologue : il imprime
    1636 tr/min et 9,35 in. Son éq. 10.1, et son propre exemple p. 603, donnent 500/561 : 1560 tr/min et 8,91 in.

LIMITES
    * Roue radiale. Une roue hélico-centrifuge ne supporte que 3 à 4 % (Nourbakhsh et al. 2008, p. 77) : non traitée.
    * Rendement supposé conservé. C'est vrai en vitesse ; au rognage il baisse : essai de Karassik (table 4),
      84 -> 82 % pour 7 % de rognage et 79 % pour 14 %. ``W_shaft`` est donc optimiste après rognage.
    * NPSH non contrôlé : voir ``pump_hydraulics`` ; la similitude ne vaut pas en cavitation.
"""
import warnings

from ThermodynamicCycles.Pump import pump_hydraulics
from ThermodynamicCycles.Pump._pump_curve import (
    PumpCurve, PumpSelectionError, clear_results, not_negative, positive)
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

#: Karassik 2008, fig. 14 (droite « radial ») ; table 5 : 0,065/0,0728 = 0,89 et 0,126/0,1418 = 0,89
STEPANOFF_RADIAL = 0.89
#: Karassik 2008, p. 2.133 ; Badr et Ahmed 2015, p. 122
USUAL_TRIM, MAX_TRIM = 0.10, 0.20


def system_head(Q, Q_req, H_req, H_static=0.0, exponent=2.0):
    """Hauteur demandée par le réseau (Rishel 2006, éq. 9.3 ; exposant 1,9 chez cet auteur)."""
    return H_static + (H_req - H_static) * (Q / Q_req) ** exponent


class Object:
    INTERFACE = {
        'titre': "Adaptation d'une pompe (vitesse, rognage)", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'X_F', 'l': 'Débits de la courbe', 'u': 'm3/h', 'defaut': None},
            {'k': 'Y_hmt', 'l': 'HMT de la courbe', 'u': 'm', 'defaut': None},
            {'k': 'Y_eta', 'l': 'Rendements de la courbe (vide : pas de puissance)', 'u': '-', 'defaut': None},
            {'k': 'N_ref', 'l': 'Vitesse de la courbe', 'u': 'tr/min', 'defaut': None},
            {'k': 'D_ref', 'l': 'Diamètre de roue de la courbe (rognage)', 'u': 'm', 'defaut': None},
            {'k': 'Q_req', 'l': 'Débit demandé', 'u': 'm3/h', 'defaut': None},
            {'k': 'H_req', 'l': 'HMT demandée', 'u': 'm', 'defaut': None},
            {'k': 'H_static', 'l': 'Part de la HMT indépendante du débit', 'u': 'm', 'defaut': 0.0},
            {'k': 'exponent', 'l': 'Exposant du réseau (1,85 à 2)', 'u': '-', 'defaut': 2.0},
            {'k': 'rho', 'l': 'Masse volumique', 'u': 'kg/m3', 'defaut': 1000.0},
            {'k': 'N_motor', 'l': 'Vitesse du moteur (rognage ; vide = celle de la courbe)', 'u': 'tr/min',
             'defaut': None},
            {'k': 'k_rutschi', 'l': 'Coefficient de Rütschi (figure 15 de Karassik)', 'u': '-', 'defaut': None},
            {'k': 'trim_max', 'l': 'Rognage maximal admis (part du diamètre)', 'u': '-', 'defaut': 0.2},
            {'k': 'N_max', 'l': 'Vitesse maximale admise (constructeur)', 'u': 'tr/min', 'defaut': None}],
        'choix': [
            {'k': 'mode', 'l': 'Adaptation', 'options': ['vitesse', 'rognage'], 'defaut': 'vitesse'},
            {'k': 'correction', 'l': 'Correction du rognage', 'options': ['stepanoff', 'rutschi', 'aucune'],
             'defaut': 'stepanoff'}],
        'resultats': [
            {'k': 'Q_op', 'l': 'Débit sans réglage', 'u': 'm3/h'},
            {'k': 'H_op', 'l': 'HMT sans réglage', 'u': 'm'},
            {'k': 'Q_eq', 'l': 'Débit du point homologue', 'u': 'm3/h'},
            {'k': 'H_eq', 'l': 'HMT du point homologue', 'u': 'm'},
            {'k': 'ratio', 'l': 'Rapport de similitude', 'u': '-'},
            {'k': 'N_new', 'l': 'Vitesse retenue', 'u': 'tr/min'},
            {'k': 'D_new', 'l': 'Diamètre de roue retenu', 'u': 'm'},
            {'k': 'trim', 'l': 'Rognage (part du diamètre)', 'u': '-'},
            {'k': 'trim_status', 'l': 'Ampleur du rognage', 'u': ''},
            {'k': 'eta', 'l': 'Rendement au point homologue', 'u': '-'},
            {'k': 'W_hydraulic', 'l': 'Puissance hydraulique', 'u': 'W'},
            {'k': 'W_shaft', 'l': "Puissance à l'arbre", 'u': 'W'},
            {'k': 'W_throttled', 'l': "Puissance à l'arbre si une vanne réglait le débit", 'u': 'W'},
            {'k': 'X_F_new', 'l': 'Débits de la courbe adaptée', 'u': 'm3/h'},
            {'k': 'Y_hmt_new', 'l': 'HMT de la courbe adaptée', 'u': 'm'}]}

    def __init__(self):
        self.Timestamp = None
        self.mode, self.correction = 'vitesse', 'stepanoff'
        self.X_F = self.Y_hmt = self.Y_eta = self.N_ref = self.D_ref = None
        self.Q_req = self.H_req = self.N_motor = self.N_max = self.k_rutschi = None
        self.H_static, self.exponent, self.rho, self.trim_max = 0.0, 2.0, 1000.0, MAX_TRIM
        clear_results(self)

    def _trim(self, r):
        """Diamètre après rognage : rapport hydraulique r à réaliser, vitesse du moteur déduite."""
        positive(D_ref=self.D_ref, trim_max=self.trim_max)
        N = self.N_ref if self.N_motor is None else self.N_motor
        positive(N_motor=N)
        rd = r * self.N_ref / N
        if rd > 1 + 1e-9:
            raise PumpSelectionError('rapport de diamètre %.3f > 1 : la roue fournie est trop petite, augmenter la '
                                     'vitesse ou choisir une autre pompe' % rd)
        if self.correction == 'rutschi':
            positive(k_rutschi=self.k_rutschi)
            k = self.k_rutschi
        else:
            k = {'stepanoff': STEPANOFF_RADIAL, 'aucune': 1.0}[self.correction]
        trim = max(0.0, k * (1 - rd))
        if trim > self.trim_max:
            raise PumpSelectionError('rognage de %.1f %% : au-delà des %.0f %% admis, choisir une autre pompe ou '
                                     'réduire la vitesse' % (100 * trim, 100 * self.trim_max))
        return N, trim

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        positive(N_ref=self.N_ref, Q_req=self.Q_req, H_req=self.H_req, rho=self.rho, exponent=self.exponent)
        not_negative(H_static=self.H_static)
        if self.H_static >= self.H_req:
            raise PumpSelectionError('H_static doit rester inférieure à H_req')
        if self.mode not in ('vitesse', 'rognage'):
            raise PumpSelectionError("mode : 'vitesse' ou 'rognage'")
        if self.correction not in ('stepanoff', 'rutschi', 'aucune'):
            raise PumpSelectionError("correction : 'stepanoff', 'rutschi' ou 'aucune'")
        curve = PumpCurve(self.X_F, self.Y_hmt, self.Y_eta)
        Q_eq = curve.homologous(self.Q_req, self.H_req)
        r = self.Q_req / Q_eq
        eta = curve.efficiency(Q_eq)
        if self.mode == 'vitesse':
            N, D, trim, status = r * self.N_ref, self.D_ref, None, None
        else:
            N, trim = self._trim(r)
            D = self.D_ref * (1 - trim)
            status = 'courant' if trim <= USUAL_TRIM else 'important'
        if self.N_max is not None and N > self.N_max:
            raise PumpSelectionError('vitesse %.0f tr/min : maximum admis %.0f tr/min' % (N, self.N_max))

        if self.mode == 'vitesse' and self.N_max is None and r > 1 + 1e-9:
            warnings.warn('Pompe : %.0f tr/min demandés, au-dessus des %.0f tr/min de la courbe. Vérifier la vitesse '
                          'maximale du constructeur et la donner dans N_max.' % (N, self.N_ref), stacklevel=3)

        # réseau : croisement stable, le dernier (au-delà la pompe ne fournit plus la hauteur demandée)
        roots = curve.crossings(lambda q: system_head(q, self.Q_req, self.H_req, self.H_static, self.exponent))
        if roots:
            self.Q_op, self.H_op = roots[-1], curve.head(roots[-1])
        self.Q_eq, self.H_eq, self.ratio = Q_eq, curve.head(Q_eq), r
        self.N_new, self.D_new, self.trim, self.trim_status, self.eta = N, D, trim, status, eta
        q = self.Q_req / 3600
        self.W_hydraulic = pump_hydraulics.hydraulic_power(q, self.H_req, self.rho)
        if eta is not None:
            self.W_shaft = self.W_hydraulic / eta
            if curve.q_min < self.Q_req <= curve.q_max and curve.head(self.Q_req) >= self.H_req:
                self.W_throttled = pump_hydraulics.shaft_power(
                    q, curve.head(self.Q_req), self.rho, curve.efficiency(self.Q_req))
        self.X_F_new = [x * r for x in curve.flows]
        self.Y_hmt_new = [h * r ** 2 for h in curve.heads]
        self.df = build_df(self, {
            'Adaptation': self.mode, 'Débit sans réglage (m3/h)': self.Q_op, 'HMT sans réglage (m)': self.H_op,
            'Débit homologue (m3/h)': Q_eq, 'HMT homologue (m)': self.H_eq, 'Rapport': r, 'Vitesse (tr/min)': N,
            'Diamètre (m)': D, 'Rognage': trim, 'Ampleur du rognage': status, 'Rendement': eta,
            'Puissance hydraulique (W)': self.W_hydraulic, "Puissance à l'arbre (W)": self.W_shaft,
            "Puissance à l'arbre avec vanne (W)": self.W_throttled})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('rishel_2006', section='9.3.1, 10.4 et 29.3', page='251, 282 et 602 à 604'),
            cite('karassik_2008', section='2.1.3', table='4 et 5', page='2.133 à 2.137'),
            cite('volk_2005', chapter=2, page='87, 122 à 125 et 153'),
            cite('badr_ahmed_2015', section='3.8.5', page='122 et 123')]
