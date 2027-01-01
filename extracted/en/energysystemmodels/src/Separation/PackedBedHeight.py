# -*- coding: utf-8 -*-
"""Hauteur de garnissage, par HETP ou par unités de transfert (DIMENSIONNEMENT).

    'HETP'        H = N x HETP x ``safety_factor`` ; HETP donnée, ou garnissage métallique Intalox de Norton :
                      HETP = A (sigma/20)^-0,15 x 1,78^mu_L          mu_L <= 0,4 cP   (éq. 2.21a)
                      HETP = B (sigma/20)^-0,19 (mu_L/0,2)^0,21      mu_L >  0,4 cP   (éq. 2.21b)
    'absorption'  H = NUT_OG x HUT_OG x ``safety_factor``, côté gaz ;  A = L/(m G)
                      NUT_OG = ln[(1 - 1/A)(y1 - m x2)/(y2 - m x2) + 1/A]/(1 - 1/A)
    'stripping'   H = NUT_OL x HUT_OL x ``safety_factor``, côté liquide
                      NUT_OL = ln[(1 - A)(x2 - y1/m)/(x1 - y1/m) + A]/(1 - A)
                  (1 : bas de colonne, entrée du gaz ; 2 : haut, entrée du liquide)

HUT globale, une seule des trois voies : ``HTU`` ; ``K_a`` et ``D`` (HUT = débit/(K_a S)) ; ``HTU_gas`` et
``HTU_liquid`` (HUT_OG = HUT_G + HUT_L/A ; HUT_OL = HUT_L + A HUT_G).

SOURCES (``references()``) : Trambouze 1999, § 2.3 p. 64 à 67 et § 2.5.2 p. 80 ; Seader 2011, § 6.7 p. 232 à 236 ;
Cussler 2009, § 10.3 p. 314 à 320.

VALIDATION (test/Reference/test_vb146_packed_column.py), calculé / publié
    Seader, Example 6.9, p. 235 : A 1,477 / 1,477 ; NUT_OG 7,49 / 7,5 ; hauteur 14,98 / 15 ft (HUT_OG 2,0 ft).
    Seader, Example 6.10, p. 236 : NUT_OG 3,78 / 3,75 ; HUT_OG 0,926 / 0,93 m (hauteur 3,5 m).
    Seader, Example 6.11, p. 236 : A 1,647 / 1,65 ; HUT_OG 2,02 / 2,02 ft (films 1,0 et 1,68 ft).
    Seader, p. 232 : 6,1 étages x HETP 2,25 ft = 13,7 / 13,7 ft.
    Cussler, Example 10.3-1, p. 318 (absorption de CO2) : hauteur 3,19 / 3,2 m.
    Cussler, Example 10.3-2, p. 319 (strippage de O2) : 2,01 / 2 m pour x sortie/x entrée = 8e-5.
    Trambouze, § 2.5.2 p. 80 (IMTP 25 mm, 11 étages, coefficient 1,13) : HETP 0,502 / 0,51 m ; hauteur 6,24 / 6,36 m
        (-1,9 % : la source arrondit la HETP avant de multiplier).

LIMITES
    * Solutions diluées : débits molaires et pente d'équilibre ``m`` constants.
    * Éq. 2.21 : volatilité relative inférieure à 3, sigma de 2 à 27 mN/m (27 au-delà), mu_L de 0,06 à 0,83 cP
      (p. 66) ; refus hors de ces viscosités et sous 2 mN/m.
    * Les HUT par corrélation (Onda) ne sont pas calculées ici.
"""
import math

from Separation._packing import PackedColumnError, positive
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

#: Trambouze 1999, p. 66 : taille (mm) -> (A, B) des éq. 2.21, en mm
INTALOX_HETP = {15: (272, 296), 25: (351, 383), 40: (412, 452), 50: (550, 599), 70: (758, 827)}


def intalox_hetp(size, sigma, mu_liquid):
    """HETP (m) du garnissage Intalox métal ; ``sigma`` N/m, ``mu_liquid`` Pa.s (éq. 2.21a et b)."""
    positive(sigma=sigma, mu_liquid=mu_liquid)
    if size not in INTALOX_HETP:
        raise PackedColumnError('taille Intalox : 15, 25, 40, 50 ou 70 mm')
    s, mu = min(sigma * 1000, 27.0), mu_liquid * 1000
    if s < 2 or not 0.06 <= mu <= 0.83:
        raise PackedColumnError('HETP Intalox : sigma >= 2 mN/m et viscosité de 0,06 à 0,83 mPa.s exigées')
    A, B = INTALOX_HETP[size]
    if mu <= 0.4:
        return A / 1000 * (s / 20) ** -0.15 * 1.78 ** mu
    return B / 1000 * (s / 20) ** -0.19 * (mu / 0.2) ** 0.21


def transfer_units(ratio, factor):
    """NUT d'un échange dilué ; ``ratio`` = écart d'entrée / écart de sortie, ``factor`` = 1/A (gaz) ou A (liquide)."""
    if abs(factor - 1) < 1e-9:
        return ratio - 1
    arg = (1 - factor) * ratio + factor
    if arg <= 0:
        raise PackedColumnError('séparation impossible, même avec une hauteur infinie : débit du fluide de lavage '
                                'ou de strippage insuffisant')
    return math.log(arg) / (1 - factor)


class Object:
    INTERFACE = {
        'titre': 'Hauteur de garnissage', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'N_stages', 'l': "Nombre d'étages théoriques (HETP)", 'u': '', 'defaut': None},
            {'k': 'HETP_given', 'l': 'HETP donnée (HETP)', 'u': 'm', 'defaut': None},
            {'k': 'sigma', 'l': 'Tension superficielle (HETP intalox)', 'u': 'N/m', 'defaut': None},
            {'k': 'mu_liquid', 'l': 'Viscosité du liquide (HETP intalox)', 'u': 'Pa.s', 'defaut': None},
            {'k': 'G_mol', 'l': 'Débit molaire de gaz', 'u': 'mol/s', 'defaut': None},
            {'k': 'L_mol', 'l': 'Débit molaire de liquide', 'u': 'mol/s', 'defaut': None},
            {'k': 'm_eq', 'l': "Pente d'équilibre m (y = m x)", 'u': '', 'defaut': None},
            {'k': 'y_in', 'l': 'Fraction molaire du gaz entrant (bas)', 'u': '', 'defaut': None},
            {'k': 'y_out', 'l': 'Fraction molaire du gaz sortant (absorption)', 'u': '', 'defaut': None},
            {'k': 'x_in', 'l': 'Fraction molaire du liquide entrant (haut)', 'u': '', 'defaut': None},
            {'k': 'x_out', 'l': 'Fraction molaire du liquide sortant (stripping)', 'u': '', 'defaut': None},
            {'k': 'HTU', 'l': 'HUT globale donnée', 'u': 'm', 'defaut': None},
            {'k': 'K_a', 'l': 'Coefficient global volumique', 'u': 'mol/(s.m3)', 'defaut': None},
            {'k': 'D', 'l': 'Diamètre de la colonne (avec K_a)', 'u': 'm', 'defaut': None},
            {'k': 'HTU_gas', 'l': 'HUT du film gazeux', 'u': 'm', 'defaut': None},
            {'k': 'HTU_liquid', 'l': 'HUT du film liquide', 'u': 'm', 'defaut': None},
            {'k': 'safety_factor', 'l': 'Coefficient de sécurité', 'u': '', 'defaut': 1.0}],
        'choix': [
            {'k': 'method', 'l': 'Méthode', 'options': ['HETP', 'absorption', 'stripping'], 'defaut': 'HETP'},
            {'k': 'intalox_size', 'l': 'Taille Intalox si HETP vide (mm)', 'options': [15, 25, 40, 50, 70],
             'defaut': 25}],
        'resultats': [
            {'k': 'H', 'l': 'Hauteur de garnissage', 'u': 'm'},
            {'k': 'HETP', 'l': 'Hauteur équivalente à un étage théorique', 'u': 'm'},
            {'k': 'NTU', 'l': "Nombre d'unités de transfert", 'u': ''},
            {'k': 'HTU_used', 'l': "Hauteur d'une unité de transfert", 'u': 'm'},
            {'k': 'A_factor', 'l': "Facteur d'absorption L/(m G)", 'u': ''},
            {'k': 'x_bottom', 'l': 'Fraction molaire du liquide en bas', 'u': ''},
            {'k': 'y_top', 'l': 'Fraction molaire du gaz en haut', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.method, self.intalox_size = 'HETP', 25
        self.N_stages = self.HETP_given = self.sigma = self.mu_liquid = None
        self.G_mol = self.L_mol = self.m_eq = self.y_in = self.y_out = self.x_in = self.x_out = None
        self.HTU = self.K_a = self.D = self.HTU_gas = self.HTU_liquid = None
        self.safety_factor = 1.0
        self.df = []

    def _htu(self, flow):
        """HUT globale : donnée, par K_a, ou par les deux films."""
        ways = [self.HTU is not None, self.K_a is not None, self.HTU_gas is not None or self.HTU_liquid is not None]
        if sum(ways) != 1:
            raise PackedColumnError('donner la HUT globale, OU K_a et le diamètre, OU les HUT des deux films')
        if ways[0]:
            positive(HTU=self.HTU)
            return self.HTU
        if ways[1]:
            positive(K_a=self.K_a, D=self.D)
            return flow / (self.K_a * math.pi * self.D ** 2 / 4)
        positive(HTU_gas=self.HTU_gas, HTU_liquid=self.HTU_liquid)
        if self.method == 'absorption':
            return self.HTU_gas + self.HTU_liquid / self.A_factor
        return self.HTU_liquid + self.A_factor * self.HTU_gas

    def _transfer(self):
        G, L, m = self.G_mol, self.L_mol, self.m_eq
        positive(G_mol=G, L_mol=L, m_eq=m)
        names = ('y_in', 'x_in', 'y_out' if self.method == 'absorption' else 'x_out')
        for k in names:
            v = getattr(self, k)
            if v is None or not 0 <= v < 1:
                raise PackedColumnError('%s : fraction molaire de 0 à 1 exigée (reçu %r)' % (k, v))
        self.A_factor = A = L / (m * G)
        if self.method == 'absorption':
            y_eq = m * self.x_in
            if not y_eq < self.y_out < self.y_in:
                raise PackedColumnError('absorption : m x(entrée) = %.3g < y sortie < y entrée exigé' % y_eq)
            self.NTU = transfer_units((self.y_in - y_eq) / (self.y_out - y_eq), 1 / A)
            self.y_top, self.x_bottom = self.y_out, self.x_in + G / L * (self.y_in - self.y_out)
            self.HTU_used = self._htu(G)
        else:
            x_eq = self.y_in / m
            if not x_eq < self.x_out < self.x_in:
                raise PackedColumnError('stripping : y(entrée)/m = %.3g < x sortie < x entrée exigé' % x_eq)
            self.NTU = transfer_units((self.x_in - x_eq) / (self.x_out - x_eq), A)
            self.x_bottom, self.y_top = self.x_out, self.y_in + L / G * (self.x_in - self.x_out)
            self.HTU_used = self._htu(L)
        self.H = self.NTU * self.HTU_used * self.safety_factor

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        positive(safety_factor=self.safety_factor)
        if self.safety_factor < 1:
            raise PackedColumnError('coefficient de sécurité inférieur à 1')
        if self.method == 'HETP':
            positive(N_stages=self.N_stages)
            if self.HETP_given is not None:
                positive(HETP_given=self.HETP_given)
                self.HETP = self.HETP_given
            else:
                self.HETP = intalox_hetp(self.intalox_size, self.sigma, self.mu_liquid)
            self.H = self.N_stages * self.HETP * self.safety_factor
        elif self.method in ('absorption', 'stripping'):
            self._transfer()
        else:
            raise PackedColumnError("méthode : 'HETP', 'absorption' ou 'stripping'")
        self.df = build_df(self, {'Méthode': self.method, 'Hauteur (m)': self.H, 'HETP (m)': self.HETP,
                                  'NUT': self.NTU, 'HUT (m)': self.HTU_used, "Facteur d'absorption": self.A_factor})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('trambouze_1999_t4', section='2.3 et 2.5.2', page='64 à 67 et 80', note='éq. 2.17 à 2.22'),
            cite('seader_2011', chapter='6', section='6.7', page='232 à 236', note='Examples 6.9 à 6.11'),
            cite('cussler_2009', chapter='10', section='10.3', page='314 à 320', note='Examples 10.3-1 et 10.3-2')]
