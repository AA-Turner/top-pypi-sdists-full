# -*- coding: utf-8 -*-
"""Réducteur ou multiplicateur : pertes mécaniques et puissance à évacuer par l'huile.

    engrenages parallèles   rendement = (rendement d'un engrènement)^(nombre de trains)
    roue et vis             e = (cos phi - f tan l)/(cos phi + f cot l)   la vis mène                éq. 13-46
                            e = (cos phi - f cot l)/(cos phi + f tan l)   la roue mène               éq. 15-55
                            f = 0,103 exp(-0,110 V^0,450) + 0,012 (V > 10 ft/min)                    éq. 15-38
                            V = pi d n/cos l ; phi : angle de pression normal, l : inclinaison du filet
    puissance d'entrée = (puissance de sortie)/rendement + pertes des paliers et du barbotage
    huile                   Q = pertes - chaleur cédée par le carter ; débit = Q/(cp dT)

``ratio`` = vitesse d'entrée / vitesse de sortie : > 1 réducteur, < 1 multiplicateur (en roue et vis : la roue mène).

VALEURS PUBLIÉES du rendement d'un engrènement parallèle (à saisir dans ``eta_mesh``) : denture extérieure rectifiée de
précision 0,99, denture commerciale 0,98 à 0,99, denture intérieure de précision 0,995 (Henriot, BM 5 624 p. 16) ; 1 à 2 % de
pertes par engrènement, 2 à 4 % pour deux trains (Shigley p. 956). Les pertes des paliers viennent de ``JournalBearing`` ou
de ``rolling_bearing`` (``P_bearings_kW``).

CARTER SANS CIRCULATION D'HUILE (roue et vis) : ``A_case`` donne la température d'équilibre du bain, coefficient d'échange
avec ou sans ventilateur sur la vis (éq. 15-50 et 15-51).

PORTS : ``Inlet`` / ``Outlet``, huile de circulation, facultative. Débit d'entrée donné : l'échauffement est calculé ; sinon
le débit est calculé pour ``dT_oil``.

REFUS : rendement hors de 0 à 1 ; roue menante autobloquante ; angle d'inclinaison au-delà du maximum de la table 15-9 ;
pertes de paliers supérieures à la puissance d'entrée ; carter cédant plus que les pertes.

SOURCES (``references()``) : Budynas et Nisbett, *Shigley's Mechanical Engineering Design* (2024), § 13-11, 15-6 et 18-1 ;
Henriot, *Engrenages*, Techniques de l'Ingénieur, BM 5 624 (2003) p. 16.

VALIDATION (test/Reference/test_vb127_mechanical_drive.py), calculé / publié
    Shigley, exemple 15-3 p. 837 à 839 (vis de 3 in à 1 800 tr/min, 24 dents, 4,58 hp en sortie) : vitesse de glissement
        1 419 / 1 419 ft/min, f 0,0178 / 0,0178, rendement 0,818 / 0,818, entrée 5,60 / 5,61 hp, pertes 1,02 / 1,02 hp, bain
        à 165,3 / 166 °F (74 °C).
    Shigley p. 956 : deux trains à 1 et 2 % donnent 2,0 et 4,0 % de pertes, pour 2 à 4 % publiés.
    NON VALIDÉ, faute de cas publié : débit d'huile d'un réducteur à engrenages parallèles.

LIMITES : ``eta_mesh`` est une donnée, constante avec la charge ; les pertes par ventilation et barbotage sont à ajouter dans
``P_bearings_kW`` ; formule de frottement AGMA pour vis acier et roue bronze lubrifiées.
"""
import math

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

KINDS = ('engrenages parallèles', 'roue et vis')
FT_PER_MIN = 0.3048 / 60.0
#: ft lbf/(min in2 °F) -> W/(m2 K)
H_CASE_UNIT = 1.3558179483 / 60.0 / 0.0254 ** 2 * 1.8
#: Table 15-9 : (angle de pression normal, inclinaison maximale), degrés
LEAD_ANGLE_MAX = ((14.5, 16.0), (20.0, 25.0), (25.0, 35.0), (30.0, 45.0))


class GearError(ValueError):
    """Transmission impossible ou hors du domaine de la source."""


def worm_friction(V):
    """Coefficient de frottement AGMA, éq. 15-38 ; ``V`` : vitesse de glissement (m/s)."""
    v = V / FT_PER_MIN
    if v <= 0:
        return 0.15
    return 0.124 * math.exp(-0.074 * v ** 0.645) if v <= 10 else 0.103 * math.exp(-0.110 * v ** 0.450) + 0.012


class Object:
    INTERFACE = {
        'titre': 'Réducteur ou multiplicateur',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'P_kW', 'l': 'Puissance connue', 'u': 'kW', 'defaut': None},
            {'k': 'speed_in_rpm', 'l': "Vitesse d'entrée", 'u': 'tr/min', 'defaut': None},
            {'k': 'ratio', 'l': "Rapport vitesse d'entrée / vitesse de sortie", 'u': '', 'defaut': None},
            {'k': 'eta_mesh', 'l': "Rendement d'un engrènement (parallèles)", 'u': '', 'defaut': 0.99},
            {'k': 'stages', 'l': 'Nombre de trains (parallèles)', 'u': '', 'defaut': 1},
            {'k': 'd_worm', 'l': 'Diamètre primitif de la vis', 'u': 'm', 'defaut': None},
            {'k': 'lead_angle', 'l': 'Inclinaison du filet de la vis', 'u': 'deg', 'defaut': None},
            {'k': 'pressure_angle', 'l': 'Angle de pression normal (vis)', 'u': 'deg', 'defaut': 20.0},
            {'k': 'P_bearings_kW', 'l': 'Pertes des paliers, joints et barbotage', 'u': 'kW', 'defaut': 0.0},
            {'k': 'P_case_kW', 'l': 'Chaleur cédée par le carter', 'u': 'kW', 'defaut': 0.0},
            {'k': 'dT_oil', 'l': "Échauffement de l'huile si son débit n'est pas donné", 'u': 'K', 'defaut': 15.0},
            {'k': 'A_case', 'l': "Surface du carter (roue et vis, sans circulation d'huile)", 'u': 'm2', 'defaut': None},
            {'k': 'T_ambient', 'l': 'Température ambiante', 'u': 'K', 'defaut': 293.15}],
        'choix': [
            {'k': 'kind', 'l': 'Type', 'options': ['engrenages parallèles', 'roue et vis'],
             'defaut': 'engrenages parallèles'},
            {'k': 'known_side', 'l': 'Puissance connue côté', 'options': ['sortie', 'entree'], 'defaut': 'sortie'},
            {'k': 'fan', 'l': 'Ventilateur sur la vis', 'options': ['non', 'oui'], 'defaut': 'non'}],
        'resultats': [
            {'k': 'eta', 'l': 'Rendement global', 'u': ''},
            {'k': 'eta_gear', 'l': 'Rendement des dentures', 'u': ''},
            {'k': 'P_in_kW', 'l': "Puissance d'entrée", 'u': 'kW'},
            {'k': 'P_out_kW', 'l': 'Puissance de sortie', 'u': 'kW'},
            {'k': 'losses_kW', 'l': 'Pertes totales', 'u': 'kW'},
            {'k': 'mesh_losses_kW', 'l': 'Pertes des dentures', 'u': 'kW'},
            {'k': 'Q_oil_kW', 'l': "Chaleur à évacuer par l'huile", 'u': 'kW'},
            {'k': 'speed_out_rpm', 'l': 'Vitesse de sortie', 'u': 'tr/min'},
            {'k': 'torque_in', 'l': "Couple d'entrée", 'u': 'N.m'},
            {'k': 'torque_out', 'l': 'Couple de sortie', 'u': 'N.m'},
            {'k': 'V_sliding', 'l': 'Vitesse de glissement (vis)', 'u': 'm/s'},
            {'k': 'friction', 'l': 'Coefficient de frottement (vis)', 'u': ''},
            {'k': 'T_sump', 'l': "Bain d'huile sans circulation (vis)", 'u': 'K'},
            {'k': 'oil_flow', 'l': "Débit d'huile", 'u': 'kg/s'},
            {'k': 'T_oil_out', 'l': 'Huile en sortie', 'u': 'K'}],
        'exemple_entrees': [{'fluide': 'Oil_ISO_VG46', 'debit_kg_s': 0.5, 't_c': 45.0, 'p_bar': 3.0}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet, self.Outlet = FluidPort(), FluidPort()
        self.P_kW = self.speed_in_rpm = self.ratio = None
        self.eta_mesh, self.stages = 0.99, 1
        self.d_worm = self.lead_angle = self.A_case = None
        self.pressure_angle = 20.0
        self.P_bearings_kW = self.P_case_kW = 0.0
        self.dT_oil, self.T_ambient = 15.0, 293.15
        self.kind, self.known_side, self.fan = KINDS[0], 'sortie', 'non'
        clear_results(self)

    def _worm_efficiency(self):
        for name in ('d_worm', 'lead_angle', 'pressure_angle'):
            v = getattr(self, name)
            if v is None or not v > 0:
                raise GearError("%s : valeur > 0 exigée pour une roue et vis (reçu %r)" % (name, v))
        limit = next((l for phi, l in LEAD_ANGLE_MAX if self.pressure_angle <= phi + 1e-9), None)
        if limit is None or self.lead_angle > limit:
            raise GearError("inclinaison de %g° pour un angle de pression de %g° : au-delà de la table 15-9 (%s)"
                            % (self.lead_angle, self.pressure_angle, 'angle de pression 30° au plus' if limit is None
                               else 'maximum %g°' % limit))
        lead, phi = math.radians(self.lead_angle), math.radians(self.pressure_angle)
        speed = self.speed_in_rpm if self.ratio > 1 else self.speed_out_rpm     # vitesse de la vis
        self.V_sliding = math.pi * self.d_worm * speed / 60.0 / math.cos(lead)
        f = self.friction = worm_friction(self.V_sliding)
        a, b = math.tan(lead), 1 / math.tan(lead)
        if self.ratio < 1:
            a, b = b, a
        e = (math.cos(phi) - f * a) / (math.cos(phi) + f * b)
        if e <= 0:
            raise GearError("roue menante autobloquante : f = %.4f, inclinaison %g° ; la vis ne peut pas être entraînée"
                            % (f, self.lead_angle))
        return e, speed

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        for name in ('P_kW', 'speed_in_rpm', 'ratio', 'dT_oil', 'T_ambient'):
            v = getattr(self, name)
            if v is None or not v > 0:
                raise GearError("%s : valeur > 0 exigée (reçu %r)" % (name, v))
        for name in ('P_bearings_kW', 'P_case_kW'):
            v = getattr(self, name)
            if v is None or not v >= 0:
                raise GearError("%s : valeur >= 0 exigée (reçu %r)" % (name, v))
        for name, options in (('kind', KINDS), ('known_side', ('sortie', 'entree')), ('fan', ('non', 'oui'))):
            if getattr(self, name) not in options:
                raise GearError("%s = %r : %s" % (name, getattr(self, name), ' ou '.join(options)))
        self.speed_out_rpm = self.speed_in_rpm / self.ratio
        if self.kind == KINDS[0]:
            if self.eta_mesh is None or not 0 < self.eta_mesh <= 1:
                raise GearError("eta_mesh : rendement entre 0 et 1 exigé (reçu %r)" % (self.eta_mesh,))
            if self.stages is None or self.stages < 1 or self.stages != int(self.stages):
                raise GearError("stages : nombre entier de trains, au moins 1 (reçu %r)" % (self.stages,))
            self.eta_gear, worm_speed = self.eta_mesh ** int(self.stages), None
        else:
            self.eta_gear, worm_speed = self._worm_efficiency()
        if self.known_side == 'sortie':
            self.P_out_kW = self.P_kW
            self.P_in_kW = self.P_kW / self.eta_gear + self.P_bearings_kW
        else:
            if self.P_bearings_kW >= self.P_kW:
                raise GearError("pertes des paliers (%g kW) au moins égales à la puissance d'entrée (%g kW)"
                                % (self.P_bearings_kW, self.P_kW))
            self.P_in_kW = self.P_kW
            self.P_out_kW = (self.P_kW - self.P_bearings_kW) * self.eta_gear
        self.losses_kW = self.P_in_kW - self.P_out_kW
        self.mesh_losses_kW = self.losses_kW - self.P_bearings_kW
        self.eta = self.P_out_kW / self.P_in_kW
        self.torque_in = 1e3 * self.P_in_kW / (2 * math.pi * self.speed_in_rpm / 60)
        self.torque_out = 1e3 * self.P_out_kW / (2 * math.pi * self.speed_out_rpm / 60)
        self.Q_oil_kW = self.losses_kW - self.P_case_kW
        if self.Q_oil_kW < 0:
            raise GearError("le carter céderait %g kW, plus que les pertes (%.3g kW)" % (self.P_case_kW, self.losses_kW))
        sump_degC = None
        if self.A_case is not None:
            if worm_speed is None:
                raise GearError("A_case : coefficient d'échange publié pour roue et vis seulement ; laisser vide")
            if not self.A_case > 0:
                raise GearError("A_case : valeur > 0 exigée, ou vide (reçu %r)" % (self.A_case,))
            h_case = (worm_speed / (3939.0 if self.fan == 'oui' else 6494.0) + 0.13) * H_CASE_UNIT
            self.T_sump = self.T_ambient + 1e3 * self.losses_kW / (h_case * self.A_case)
            sump_degC = self.T_sump - 273.15
        self._oil()
        self.df = build_df(self, {
            "Puissance d'entrée (kW)": self.P_in_kW, 'Puissance de sortie (kW)': self.P_out_kW, 'Rendement': self.eta,
            'Pertes totales (kW)': self.losses_kW, "Chaleur à évacuer par l'huile (kW)": self.Q_oil_kW,
            'Vitesse de sortie (tr/min)': self.speed_out_rpm, 'Couple de sortie (N.m)': self.torque_out,
            "Débit d'huile (kg/s)": self.oil_flow,
            "Bain d'huile (°C)": sump_degC})

    def _oil(self):
        """Huile de circulation ; sans port raccordé, seule la chaleur à évacuer est rendue."""
        p = self.Inlet
        if p.P is None or p.h is None:
            return
        T1, Q = ThermoPropsSI('T', 'P', p.P, 'H', p.h, p.fluid), 1e3 * self.Q_oil_kW
        self.oil_flow = p.F if p.F else Q / (ThermoPropsSI('H', 'P', p.P, 'T', T1 + self.dT_oil, p.fluid) - p.h)
        h2 = p.h + Q / self.oil_flow if Q > 0 else p.h
        self.Outlet.fluid = p.fluid
        self.Outlet.h, self.Outlet.F, self.Outlet.P = h2, self.oil_flow, p.P
        self.T_oil_out = ThermoPropsSI('T', 'P', p.P, 'H', h2, p.fluid)


def references():
    from ThermodynamicCycles.References import cite
    return [cite('shigley_2024', chapter='15', page='834 à 839 et 956', note='éq. 15-38 et 15-49 à 15-55, exemple 15-3'),
            cite('ti_bm5624', page='16', note="rendement d'un engrènement")]
