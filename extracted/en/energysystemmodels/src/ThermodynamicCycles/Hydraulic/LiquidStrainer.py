# -*- coding: utf-8 -*-
"""Filtre ou crépine sur liquide (Y, panier, cartouche, tamis) : pertes de charge propre et encrassée (COMPORTEMENT).

Le choix de la taille (Kv et surface de toile) se fait avec ``LiquidStrainerDesign`` (mêmes équations).

    propre     'Kv'    dP = (Q/Kv)^2 (rho/rho0)          Q m3/h, dP bar, rho0 eau à 15 °C (coefficient du constructeur)
               'K'     dP = K rho V^2/2                  V dans la conduite de diamètre D
               'toile' dP = zeta(f) rho w^2/2            toile seule, w = Q/A_screen ; le corps n'est pas compté
    encrassé           dP = dP propre + [zeta(f (1 - c)) - zeta(f)] rho w^2/2

``f`` est la fraction ouverte de la toile propre, ``c`` (``clogging``) la part des ouvertures bouchées, ``A_screen`` la
surface totale de toile. zeta vient de ``ScreenGrid`` (grillage, Idel'chik 8.6) ou de ``ThickGridPlate`` (tôle perforée,
Idel'chik 8.3) : aucune corrélation n'est recodée ici.

HYPOTHÈSE de l'encrassement (non publiée comme telle) : des ouvertures entièrement bouchées, réparties uniformément ;
les autres gardent leur forme. Le colmatage localisé, le gâteau et la déformation des dépôts ne sont pas représentés.

``dP_max`` (perte admissible, facultative) donne ``F_max``, débit où elle est atteinte au colmatage actuel, et
``clogging_limit``, colmatage où elle est atteinte au débit actuel. Repère : crépine provisoire d'aspiration de pompe
alimentaire à nettoyer dès 15 à 20 kPa (Karassik 2008, p. 13.34).

SOURCES (``references()``) : Idel'chik 2008, éq. 8.3 p. 577, diagrammes 8.3 p. 594 et 8.6 p. 598 ; ANSI/ISA-75.01.01-2002
éq. 1 (Kv) ; Spirax Sarco 2005, module 12.4 (Kv et surface libre des filtres) ; Han 2008, p. 177.

VALIDATION (test/Reference/test_vb124_liquid_strainer.py), calculé / publié
    Han 2008, p. 177 : crépine d'aspiration K = 20, conduite de 10 cm, 14 L/s : 3,240 / 3,24 m d'eau.
    Spirax Sarco 2005, p. 12.4.10, question 5 : 360 trous de 3,2 mm sur 73 cm2 : 39,7 / 40 % de surface libre.
    Idel'chik 2008, p. 598, table de zeta, toile f = 0,50 colmatée à 40 % (f = 0,30) : 6,35 / 6,20 (+2,5 %, écart entre
        la table et la formule de la même page) ; à 80 % (f = 0,10) : 82,2 / 82,0.
    AUCUN essai publié de filtre encrassé n'a été trouvé : la perte encrassée n'est validée que par la loi zeta(f).

LIMITES
    * Liquide seulement. Gaz et vapeur refusés : Spirax Sarco, ex. 12.4.1 (vapeur, Kv = 29), publie 0,05 bar par une loi
      propre à la vapeur, là où la loi des liquides donnerait 0,064 bar.
    * Kv et K du constructeur valent pour la toile livrée et un écoulement turbulent ; pas de correction de viscosité.
    * Masse retenue : non calculée, aucune relation publiée masse -> ouvertures bouchées n'a été trouvée ; ``clogging`` se
      saisit, ou se déduit d'une perte mesurée en la donnant comme ``dP_max`` (lire ``clogging_limit``).
"""
import math

from scipy.optimize import brentq

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.Hydraulic import ScreenGrid, ThickGridPlate
from ThermodynamicCycles.Hydraulic.GeneralValve import rho_eau_15C
from ThermodynamicCycles.Hydraulic.fluid_regime import detect_regime
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

CLEAN_LOSSES = ('Kv', 'K', 'toile')
SCREENS = ('grillage', 'tole_perforee')
#: colmatage le plus fort essayé par la recherche de ``clogging_limit``
CLOGGING_MAX = 0.999


class StrainerError(ValueError):
    """Donnée impossible ou cas que les sources ne traitent pas."""


def perforated_free_area(n, d, A):
    """Fraction ouverte d'une tôle : n trous de diamètre d (m) sur la surface A (m2). Spirax Sarco 2005, p. 12.4.10."""
    check_positive(n=n, d=d, A=A)
    f = n * math.pi * d * d / 4.0 / A
    if f >= 1:
        raise StrainerError("surface des trous supérieure à celle de la tôle (%.2f)" % f)
    return f


def check_positive(**values):
    for name, v in values.items():
        if v is None or not v > 0:
            raise StrainerError("%s : valeur > 0 exigée (reçu %r)" % (name, v))


def check_clogging(c):
    if c is None or not 0 <= c < 1:
        raise StrainerError("clogging : part des ouvertures bouchées entre 0 et 1 exclu exigée (reçu %r)" % (c,))


def check_screen(m):
    """Données de la toile : fraction ouverte et, pour une tôle, rapport épaisseur / trou."""
    if m.screen not in SCREENS:
        raise StrainerError("toile %r inconnue : %s" % (m.screen, ', '.join(SCREENS)))
    if m.f_open is None or not 0 < m.f_open < 1:
        raise StrainerError("f_open : fraction ouverte de la toile entre 0 et 1 exigée (reçu %r)" % (m.f_open,))
    if m.screen == 'tole_perforee':
        check_positive(plate_l_over_d=m.plate_l_over_d)
    elif m.d_wire is not None:
        check_positive(d_wire=m.d_wire)


def liquid_state(port):
    """Masse volumique du liquide à l'entrée ; refuse tout autre état."""
    if port.fluid is None or port.P is None or port.h is None:
        raise StrainerError("Inlet : fluide, pression et enthalpie exigés")
    if port.F is None or not port.F > 0:
        raise StrainerError("Inlet.F : débit > 0 exigé (reçu %r)" % (port.F,))
    regime = detect_regime(port.fluid, port.P, port.h).regime
    if regime != 'liquid':
        raise StrainerError("filtre sur liquide : état d'entrée %r non traité" % regime)
    return ThermoPropsSI('D', 'P', port.P, 'H', port.h, port.fluid)


def screen_loss(m, F, A, clogging):
    """(perte de charge Pa, zeta) de la toile de surface A sous le débit F, ouvertures bouchées comprises."""
    f = m.f_open * (1.0 - clogging)
    if m.screen == 'grillage':
        g = ScreenGrid.Object()
        g.porosity, g.d_wire, g.k0 = f, m.d_wire, m.k0
    else:
        g = ThickGridPlate.Object()
        g.free_area_ratio, g.l_over_dh = f, m.plate_l_over_d
    g.d_hyd = math.sqrt(4.0 * A / math.pi)              # diamètre équivalent : seule la surface compte
    g.Inlet.fluid, g.Inlet.P, g.Inlet.h, g.Inlet.F = m.Inlet.fluid, m.Inlet.P, m.Inlet.h, F
    g.calculate()
    return g.delta_P, g.ksi_loc


def set_outlet(m, F, dP):
    """Sortie isenthalpe ; refuse une pression nulle ou un liquide qui se vaporise."""
    P2 = m.Inlet.P - dP
    if not P2 > 0:
        raise StrainerError("perte de charge %.0f kPa supérieure à la pression d'entrée %.0f kPa" % (dP / 1e3, m.Inlet.P / 1e3))
    if detect_regime(m.Inlet.fluid, P2, m.Inlet.h).regime != 'liquid':
        raise StrainerError("le liquide se vaporise dans le filtre (sortie à %.0f kPa) : non traité" % (P2 / 1e3))
    m.Outlet.fluid, m.Outlet.h, m.Outlet.F, m.Outlet.P = m.Inlet.fluid, m.Inlet.h, F, P2


class Object:
    INTERFACE = {
        'titre': 'Filtre ou crépine sur liquide (existant)', 'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'Kv', 'l': 'Kv du constructeur, filtre propre', 'u': 'm3/h', 'defaut': None},
            {'k': 'K', 'l': 'Coefficient K, filtre propre', 'u': '', 'defaut': None},
            {'k': 'D', 'l': 'Diamètre intérieur de conduite', 'u': 'm', 'defaut': None},
            {'k': 'A_screen', 'l': 'Surface totale de toile', 'u': 'm2', 'defaut': None},
            {'k': 'f_open', 'l': 'Fraction ouverte de la toile propre', 'u': '', 'defaut': None},
            {'k': 'clogging', 'l': 'Part des ouvertures bouchées', 'u': '', 'defaut': 0.0},
            {'k': 'dP_max', 'l': 'Perte de charge admissible (vide = non étudiée)', 'u': 'Pa', 'defaut': None},
            {'k': 'd_wire', 'l': 'Diamètre du fil (vide = pas de correction à bas Reynolds)', 'u': 'm', 'defaut': None},
            {'k': 'k0', 'l': "État de surface du fil (1 neuf ; 1,3 courant)", 'u': '', 'defaut': 1.3},
            {'k': 'plate_l_over_d', 'l': 'Tôle : épaisseur / diamètre des trous', 'u': '', 'defaut': None}],
        'choix': [{'k': 'clean_loss', 'l': 'Perte du filtre propre', 'options': ['Kv', 'K', 'toile'], 'defaut': 'Kv'},
                  {'k': 'screen', 'l': 'Toile', 'options': ['grillage', 'tole_perforee'], 'defaut': 'grillage'}],
        'resultats': [
            {'k': 'dP', 'l': 'Perte de charge', 'u': 'Pa'},
            {'k': 'dP_clean', 'l': 'Perte de charge du filtre propre', 'u': 'Pa'},
            {'k': 'dP_clogging', 'l': "Part due à l'encrassement", 'u': 'Pa'},
            {'k': 'V_pipe', 'l': 'Vitesse dans la conduite', 'u': 'm/s'},
            {'k': 'V_screen', 'l': 'Vitesse devant la toile', 'u': 'm/s'},
            {'k': 'zeta_screen', 'l': 'Coefficient de perte de la toile', 'u': ''},
            {'k': 'to_clean', 'l': 'Perte admissible dépassée', 'u': ''},
            {'k': 'F_max', 'l': 'Débit à la perte admissible', 'u': 'kg/s'},
            {'k': 'clogging_limit', 'l': 'Colmatage à la perte admissible', 'u': ''}],
        'exemple_entrees': [{'fluide': 'Water', 'debit_kg_s': 13.95, 't_c': 27.0, 'p_bar': 3.0}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet, self.Outlet = FluidPort(), FluidPort()
        self.Kv = self.K = self.D = self.A_screen = self.f_open = self.dP_max = None
        self.d_wire = self.plate_l_over_d = None
        self.clogging, self.k0 = 0.0, 1.3
        self.clean_loss, self.screen = 'Kv', 'grillage'
        clear_results(self)

    def _clean(self, F):
        Q = F / self.rho
        if self.clean_loss == 'Kv':
            return 1e5 * (3600.0 * Q / self.Kv) ** 2 * self.rho / rho_eau_15C()
        if self.clean_loss == 'K':
            return self.K * self.rho * (4.0 * Q / (math.pi * self.D ** 2)) ** 2 / 2.0
        return screen_loss(self, F, self.A_screen, 0.0)[0]

    def _total(self, F, clogging):
        dP = self._clean(F)
        if clogging:
            dP += screen_loss(self, F, self.A_screen, clogging)[0] - screen_loss(self, F, self.A_screen, 0.0)[0]
        return dP

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        if self.clean_loss not in CLEAN_LOSSES:
            raise StrainerError("perte du filtre propre %r : %s" % (self.clean_loss, ', '.join(CLEAN_LOSSES)))
        check_positive(k0=self.k0)
        check_clogging(self.clogging)
        for name in ('Kv', 'K', 'D', 'dP_max', 'A_screen'):
            if getattr(self, name) is not None:
                check_positive(**{name: getattr(self, name)})
        needed = {'Kv': ('Kv',), 'K': ('K', 'D'), 'toile': ('A_screen',)}[self.clean_loss]
        check_positive(**{name: getattr(self, name) for name in needed})
        with_screen = self.clean_loss == 'toile' or self.clogging > 0 or (
            self.A_screen is not None and self.f_open is not None)
        if with_screen:
            check_positive(A_screen=self.A_screen)
            check_screen(self)
        self.rho, F = liquid_state(self.Inlet), self.Inlet.F
        self.dP_clean = self._clean(F)
        self.dP = self._total(F, self.clogging)
        self.dP_clogging = self.dP - self.dP_clean
        if self.D is not None:
            self.V_pipe = 4.0 * F / (self.rho * math.pi * self.D ** 2)
        if with_screen:
            self.V_screen = F / (self.rho * self.A_screen)
            self.zeta_screen = screen_loss(self, F, self.A_screen, self.clogging)[1]
        if self.dP_max is not None:
            self.to_clean = self.dP > self.dP_max
            self.F_max = self._flow_at(self.dP_max)
            if with_screen and self.dP_clean < self.dP_max < self._total(F, CLOGGING_MAX):
                self.clogging_limit = brentq(lambda c: self._total(F, c) - self.dP_max, 0.0, CLOGGING_MAX, xtol=1e-12)
        set_outlet(self, F, self.dP)
        self.df = build_df(self, {
            'Débit (kg/s)': F, 'Perte de charge (kPa)': self.dP / 1e3, 'Perte propre (kPa)': self.dP_clean / 1e3,
            "Part due à l'encrassement (kPa)": self.dP_clogging / 1e3, 'Ouvertures bouchées': self.clogging,
            'Vitesse devant la toile (m/s)': self.V_screen, 'Débit à la perte admissible (kg/s)': self.F_max,
            'Colmatage à la perte admissible': self.clogging_limit})

    def _flow_at(self, dP):
        """Débit où la perte vaut dP. zeta(Re) d'Idel'chik saute à Re_fil = 50 : une racine non atteinte est refusée."""
        F = self.Inlet.F * math.sqrt(dP / self.dP)
        low, high = F, F
        while self._total(low, self.clogging) > dP:
            low /= 2.0
        while self._total(high, self.clogging) < dP:
            high *= 2.0
        if low < high:
            F = brentq(lambda x: self._total(x, self.clogging) - dP, low, high, rtol=1e-13)
        if abs(self._total(F, self.clogging) / dP - 1.0) > 1e-6:
            raise StrainerError("aucun débit ne donne exactement %.0f Pa : saut de la corrélation d'Idel'chik à Re = 50 "
                                "(retirer d_wire)" % dP)
        return F


def references():
    from ThermodynamicCycles.References import cite
    return [cite('idelchik', chapter='8', page='577, 594, 598', note='éq. 8.3, diagrammes 8.3 et 8.6'),
            cite('spirax_sarco_2005', section='module 12.4', page='12.4.7 et 12.4.10'),
            cite('han_2008', page='177', note='crépine K = 20'),
            cite('karassik_2008', chapter='13.1', page='13.34', note='15 à 20 kPa : nettoyage')]
