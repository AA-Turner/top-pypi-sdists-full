# -*- coding: utf-8 -*-
"""Roue thermique (régénérateur rotatif à contre-courant) : efficacité par sa géométrie et sa vitesse (COMPORTEMENT).

    NTU_o = 1/[C_min (1/(hA)_c + 1/(hA)_f)]     C* = C_min/C_max     C_r* = M c_w N/C_min
    eps_cc = [1 - exp(-NTU_o (1 - C*))]/[1 - C* exp(-NTU_o (1 - C*))]          contre-courant
    kays_london   eps = eps_cc [1 - 1/(9 C_r*^1,93)]
    razelos       eps d'une roue équilibrée équivalente (NTU_m, C_r,m), ramenée à C* < 1

Surface d'échange : volume de matrice x compacité ``beta``, réduite des joints, partagée selon ``frac_hot``. La roue à
efficacité IMPOSÉE sur air humide est ``AHU.HeatRecovery.Thermal_wheel_exchanger``.

BILAN ET TEMPÉRATURES DE SORTIE : DEUX LECTURES, UNE SEULE FAIT FOI
    ``Q = eps C_min (T_h,e - T_c,e)`` est calculé avec les débits de capacité ``F cp`` : ``cp_hot`` / ``cp_cold`` saisis
    (ceux de l'ouvrage), sinon la moyenne du fluide du port entre les deux températures d'entrée.
    * FAIT FOI : l'état des ports de sortie, ``h_s = h_e -/+ Q/F``. Le bilan d'enthalpie ferme exactement des deux côtés
      (``F |h_e - h_s| = Q``). ``T_hot_out`` et ``T_cold_out`` sont les températures de ces ports, lues sur les propriétés
      réelles du fluide du port : c'est ce que voit l'appareil placé en aval.
    * PUBLIÉE À PART : ``T_hot_out_cp`` et ``T_cold_out_cp`` = ``T_e -/+ Q/(F cp)``, la lecture à chaleur massique
      constante, celle du calcul à la main de l'ouvrage ; elle ferme ``Q = F cp |T_e - T_s|`` avec le cp qui a servi à Q.
    Les deux lectures ne coïncident que si le cp qui a servi à Q est la chaleur massique moyenne du fluide du port entre
    son entrée et sa sortie, publiée sous ``cp_hot_port`` / ``cp_cold_port``. Un écart de plus de 1 % (la précision de
    l'éq. 5.62) est signalé dans ``warning``.
    ÉCART MESURÉ, DOCUMENTÉ, NON CORRIGÉ, sur l'Example 5.1 rejoué avec des ports en ``Air`` (l'ouvrage donne 1 110 J/kg/K
    pour son gaz chaud et 1 005 pour l'air) : gaz chaud 133,1 °C au port contre 146,5 °C à cp saisi (cp moyen de l'air du
    port 1 030,6 J/kg/K, saisi +7,7 %) ; air 253,7 contre 256,5 °C (1 017,5 J/kg/K, saisi -1,2 %). L'ouvrage ne publie
    pas de température de sortie. Pour les rapprocher : donner au port le fluide réel (fumées), ou laisser ``cp`` vides.

SOURCES (``references()``) : Shah et Sekulic 2003, § 5.2, éq. 5.55 à 5.68, p. 319 à 336.

VALIDATION (test/Reference/test_vb145_rotary_regenerator.py), calculé / publié
    Shah et Sekulic 2003, Example 5.1, p. 327 à 330 (roue de 2 m, gaz à 320 °C) : A 1 343,6 / 1 343,6 m2 ; M 2 328,9 / 2 328,9 kg ;
        NTU 2,604 / 2,606 ; C_r* 9,85 / 9,86 ; eps 0,7842 / 0,7844 et razelos 0,7839 / 0,7842 ; 1 599 / 1 598 kW.
    Shah et Sekulic 2003, Example 5.2, p. 330 à 334 : à 5, 10 et 20 tr/min, eps 0,4297 / 0,4297 ; 0,4698 / 0,4697 ; 0,4803 /
        0,4803 et 1 036 / 1 036 ; 1 133 / 1 133 ; 1 158 / 1 158 kW.
    Shah et Sekulic 2003, Example 5.3, p. 334 à 336 (turbine de véhicule, deux disques) : NTU 6,821 / 6,819 ; eps 0,8893 / 0,8893.
    Shah et Sekulic 2003, table 5.1, p. 323 (solution exacte de Bačlić, C* = 1), NTU 3, 5 et 10, C_r* de 1 à 5 : 5 valeurs à
        0,13 % près.

LIMITES
    * Chaleur sensible seule : ni condensation ni dessiccation ; sans fuite aux joints, sans gaz entraîné par la rotation, sans
      conduction axiale dans la matrice.
    * Précision de 1 % (éq. 5.62) pour C_r* >= 1,5 à C* = 0,9 et C_r* >= 2 à C* = 0,7, eps <= 0,9 ; ``warning`` signale la sortie
      de ce domaine. (hA)* de 0,25 à 4.
    * Coefficients d'échange donnés. ``cp`` vides : moyenne entre les deux températures d'entrée (et non entre l'entrée et
      la sortie de chaque gaz : sur l'Example 5.1 sans cp saisis, les deux lectures de la température de sortie diffèrent
      encore de 1,4 K côté chaud et de 1,3 K côté froid, cp du calcul à moins de 1 % de celui du port).
"""
import math

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

METHODS = ('kays_london', 'razelos')
#: écart signalé entre le cp du calcul et celui du fluide du port : la précision de 1 % de l'éq. 5.62
CP_GAP_NOTED = 0.01


class RegeneratorError(ValueError):
    """Donnée impossible ou hors du domaine de la corrélation."""


def check_positive(**values):
    for name, v in values.items():
        if v is None or not v > 0:
            raise RegeneratorError('%s : valeur > 0 exigée (reçu %r)' % (name, v))


def counterflow(NTU, C):
    """Efficacité d'un échangeur à contre-courant (éq. 5.63) ; ``C`` = C_min/C_max."""
    if 1 - C < 1e-9:
        return NTU / (1 + NTU)
    e = math.exp(-NTU * (1 - C))
    return (1 - e) / (1 - C * e)


def rotation_factor(Cr):
    """1 - 1/(9 C_r*^1,93), éq. 5.62."""
    f = 1 - 1 / (9 * Cr ** 1.93)
    if f <= 0:
        raise RegeneratorError('C_r* = %.3g : roue trop lente ou trop légère pour la corrélation' % Cr)
    return f


def effectiveness(NTU, C, Cr, method='kays_london'):
    """Efficacité du régénérateur, éq. 5.62 (kays_london) ou 5.64 à 5.68 (razelos)."""
    if method == 'kays_london':
        return counterflow(NTU, C) * rotation_factor(Cr)
    NTU_m, Cr_m = 2 * NTU * C / (1 + C), 2 * Cr * C / (1 + C)
    e_r = NTU_m / (1 + NTU_m) * rotation_factor(Cr_m)
    if 1 - C < 1e-9:
        return e_r
    x = math.exp(e_r * (C ** 2 - 1) / (2 * C * (1 - e_r)))
    return (1 - x) / (1 - C * x)


class Object:
    INTERFACE = {
        'titre': 'Roue thermique (efficacité-NTU)', 'entrees': ['Hot_Inlet', 'Cold_Inlet'], 'sorties': ['Hot_Outlet', 'Cold_Outlet'],
        'parametres': [
            {'k': 'D', 'l': 'Diamètre de la roue', 'u': 'm', 'defaut': None},
            {'k': 'D_hub', 'l': 'Diamètre du moyeu', 'u': 'm', 'defaut': 0.0},
            {'k': 'L', 'l': 'Épaisseur de matrice (dans le sens des gaz)', 'u': 'm', 'defaut': None},
            {'k': 'n_wheels', 'l': 'Roues en parallèle', 'u': '', 'defaut': 1.0},
            {'k': 'rpm', 'l': 'Vitesse de rotation', 'u': 'tr/min', 'defaut': None},
            {'k': 'beta', 'l': "Compacité (surface d'échange par volume)", 'u': 'm2/m3', 'defaut': None},
            {'k': 'porosity', 'l': 'Porosité de la matrice', 'u': '', 'defaut': None},
            {'k': 'rho_w', 'l': 'Masse volumique du matériau', 'u': 'kg/m3', 'defaut': None},
            {'k': 'M_w', 'l': 'Masse de matrice (vide = calculée)', 'u': 'kg', 'defaut': None},
            {'k': 'c_w', 'l': 'Chaleur massique du matériau', 'u': 'J/kg/K', 'defaut': None},
            {'k': 'frac_seal', 'l': 'Part de face couverte par les joints', 'u': '', 'defaut': 0.0},
            {'k': 'frac_hot', 'l': 'Part de face côté chaud', 'u': '', 'defaut': 0.5},
            {'k': 'h_hot', 'l': "Coefficient d'échange côté chaud", 'u': 'W/m2/K', 'defaut': None},
            {'k': 'h_cold', 'l': "Coefficient d'échange côté froid", 'u': 'W/m2/K', 'defaut': None},
            {'k': 'cp_hot', 'l': 'Chaleur massique du gaz chaud (vide = calculée)', 'u': 'J/kg/K', 'defaut': None},
            {'k': 'cp_cold', 'l': 'Chaleur massique du gaz froid (vide = calculée)', 'u': 'J/kg/K', 'defaut': None}],
        'choix': [{'k': 'method', 'l': 'Méthode', 'options': ['kays_london', 'razelos'], 'defaut': 'kays_london'}],
        'resultats': [
            {'k': 'eff', 'l': 'Efficacité', 'u': ''},
            {'k': 'Q', 'l': 'Puissance récupérée', 'u': 'W'},
            {'k': 'T_hot_out', 'l': 'Température de sortie du gaz chaud', 'u': '°C'},
            {'k': 'T_cold_out', 'l': 'Température de sortie du gaz froid', 'u': '°C'},
            {'k': 'T_hot_out_cp', 'l': 'Sortie du gaz chaud, lecture à cp constant', 'u': '°C'},
            {'k': 'T_cold_out_cp', 'l': 'Sortie du gaz froid, lecture à cp constant', 'u': '°C'},
            {'k': 'cp_hot_port', 'l': 'Chaleur massique moyenne du gaz chaud du port', 'u': 'J/kg/K'},
            {'k': 'cp_cold_port', 'l': 'Chaleur massique moyenne du gaz froid du port', 'u': 'J/kg/K'},
            {'k': 'NTU', 'l': 'NTU_o', 'u': ''},
            {'k': 'C_star', 'l': 'Rapport des débits de capacité C*', 'u': ''},
            {'k': 'Cr_star', 'l': 'Débit de capacité de la matrice C_r*', 'u': ''},
            {'k': 'eff_cf', 'l': 'Efficacité à vitesse infinie', 'u': ''},
            {'k': 'A_total', 'l': "Surface d'échange", 'u': 'm2'},
            {'k': 'm_matrix', 'l': 'Masse de matrice', 'u': 'kg'},
            {'k': 'warning', 'l': 'Avertissement', 'u': ''}],
        'exemple_entrees': [{'fluide': 'Air', 'debit_kg_s': 8.3, 't_c': 320.0, 'p_bar': 1.01325},
                            {'fluide': 'Air', 'debit_kg_s': 6.9, 't_c': 26.0, 'p_bar': 1.01325}]}

    def __init__(self):
        self.Timestamp = None
        self.Hot_Inlet, self.Cold_Inlet = FluidPort(), FluidPort()
        self.Hot_Outlet, self.Cold_Outlet = FluidPort(), FluidPort()
        for p in self.INTERFACE['parametres'] + self.INTERFACE['choix']:
            setattr(self, p['k'], p['defaut'])
        clear_results(self)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        if self.method not in METHODS:
            raise RegeneratorError('method = %r : %s' % (self.method, ', '.join(METHODS)))
        check_positive(D=self.D, L=self.L, n_wheels=self.n_wheels, rpm=self.rpm, beta=self.beta, c_w=self.c_w,
                       h_hot=self.h_hot, h_cold=self.h_cold)
        if not 0 <= self.D_hub < self.D or not 0 <= self.frac_seal < 1 or not 0 < self.frac_hot < 1:
            raise RegeneratorError('D_hub (0 à D), frac_seal (0 à 1) ou frac_hot (0 à 1) impossible : %g, %g, %g'
                                   % (self.D_hub, self.frac_seal, self.frac_hot))
        volume = math.pi / 4 * (self.D ** 2 - self.D_hub ** 2) * self.L * self.n_wheels
        M = self.M_w
        if M is None:
            check_positive(porosity=self.porosity, rho_w=self.rho_w)
            if not self.porosity < 1:
                raise RegeneratorError('porosity : moins de 1 (reçu %g)' % self.porosity)
            M = volume * (1 - self.porosity) * self.rho_w
        check_positive(M_w=M)
        A = volume * self.beta * (1 - self.frac_seal)
        a, b = self.Hot_Inlet, self.Cold_Inlet
        check_positive(**{'Hot_Inlet.F': a.F, 'Cold_Inlet.F': b.F})
        T_h, T_c = (ThermoPropsSI('T', 'P', p.P, 'H', p.h, p.fluid) for p in (a, b))
        if not T_h > T_c:
            raise RegeneratorError('gaz chaud à %.1f °C et gaz froid à %.1f °C : entrées inversées' % (T_h - 273.15, T_c - 273.15))
        C_h = a.F * (self._mean_cp(a, T_h, T_c) if self.cp_hot is None else self.cp_hot)
        C_c = b.F * (self._mean_cp(b, T_h, T_c) if self.cp_cold is None else self.cp_cold)
        check_positive(cp_hot=C_h, cp_cold=C_c)
        C_min, C_max = min(C_h, C_c), max(C_h, C_c)
        hA_h, hA_c = self.h_hot * A * self.frac_hot, self.h_cold * A * (1 - self.frac_hot)
        NTU, C, Cr = 1 / (C_min * (1 / hA_h + 1 / hA_c)), C_min / C_max, M * self.c_w * self.rpm / 60 / C_min
        eff = effectiveness(NTU, C, Cr, self.method)
        notes = []
        if eff > 0.9:
            notes.append('efficacité au-delà de 0,9')
        if Cr < max(1.5, 1.5 + 2.5 * (0.9 - C)):                  # 1,5 à C* = 0,9 et 2 à C* = 0,7
            notes.append('C_r* trop faible pour une précision de 1 %')
        if not 0.25 <= hA_c / hA_h <= 4:
            notes.append('(hA)* hors de 0,25 à 4')
        self.eff, self.eff_cf, self.NTU, self.C_star, self.Cr_star = eff, counterflow(NTU, C), NTU, C, Cr
        self.A_total, self.m_matrix = A, M
        self.Q = eff * C_min * (T_h - T_c)
        # l'état des ports de sortie fait foi : bilan d'enthalpie exact, températures lues sur le fluide du port
        for port, out, sign in ((a, self.Hot_Outlet, -1), (b, self.Cold_Outlet, 1)):
            out.fluid, out.P, out.F, out.h = port.fluid, port.P, port.F, port.h + sign * self.Q / port.F
        T_ho, T_co = (ThermoPropsSI('T', 'P', p.P, 'H', p.h, p.fluid) for p in (self.Hot_Outlet, self.Cold_Outlet))
        self.T_hot_out, self.T_cold_out = T_ho - 273.15, T_co - 273.15
        # lecture à chaleur massique constante, avec le cp qui a servi à Q : Q = F cp |T_e - T_s|
        self.T_hot_out_cp, self.T_cold_out_cp = T_h - self.Q / C_h - 273.15, T_c + self.Q / C_c - 273.15
        self.cp_hot_port, self.cp_cold_port = self.Q / (a.F * (T_h - T_ho)), self.Q / (b.F * (T_co - T_c))
        for name, C_used, F, cp_port, T_port, T_cp in (
                ('chaud', C_h, a.F, self.cp_hot_port, self.T_hot_out, self.T_hot_out_cp),
                ('froid', C_c, b.F, self.cp_cold_port, self.T_cold_out, self.T_cold_out_cp)):
            gap = C_used / F / cp_port - 1
            if abs(gap) > CP_GAP_NOTED:
                notes.append('gaz %s : cp du calcul %.0f J/kg/K, %+.1f %% par rapport au fluide du port (%.0f) ; sortie '
                             '%.1f °C au port (fait foi) contre %.1f °C à cp constant'
                             % (name, C_used / F, 100 * gap, cp_port, T_port, T_cp))
        self.warning = ' ; '.join(notes)
        self.df = build_df(self, {
            'Efficacité': eff, 'Puissance récupérée (kW)': self.Q / 1e3, 'Sortie gaz chaud (°C)': self.T_hot_out,
            'Sortie gaz froid (°C)': self.T_cold_out, 'Sortie gaz chaud à cp constant (°C)': self.T_hot_out_cp,
            'Sortie gaz froid à cp constant (°C)': self.T_cold_out_cp, 'cp moyen du gaz chaud du port (J/kg/K)': self.cp_hot_port,
            'cp moyen du gaz froid du port (J/kg/K)': self.cp_cold_port, 'NTU': NTU, 'C*': C, 'Cr*': Cr, 'Efficacité à vitesse infinie': self.eff_cf,
            "Surface d'échange (m2)": A, 'Masse de matrice (kg)': M, 'Avertissement': self.warning})

    @staticmethod
    def _mean_cp(port, T_h, T_c):
        h_h, h_c = (ThermoPropsSI('H', 'P', port.P, 'T', T, port.fluid) for T in (T_h, T_c))
        return (h_h - h_c) / (T_h - T_c)


def references():
    from ThermodynamicCycles.References import cite
    return [cite('shah_sekulic_2003', section='5.2', page='319 à 336',
                 note='éq. 5.55 à 5.68, table 5.1, Examples 5.1 à 5.3')]
