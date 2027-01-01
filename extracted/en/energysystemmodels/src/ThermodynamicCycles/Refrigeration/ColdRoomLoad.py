# -*- coding: utf-8 -*-
"""Bilan frigorifique d'une chambre froide (BILAN) : parois, produits, air neuf ou portes, apports internes, dégivrage.

    parois      Q = U A (T_ext + dT_soleil - T_int)           1/U = 1/h_int + x/k + 1/h_ext
    produits    Q = [m (c_1 (T_1 - T_f) + L_f + c_2 (T_f - T_3)) + m_emb c_emb (T_1 - T_3)]/durée + m_stock q_respiration
    portes      Q = 0,221 A (h_e - h_i) rho_i (1 - rho_e/rho_i)^0,5 (g H)^0,5 F_m D_t D_f (1 - E)      (Gosney et Olama)
                F_m = [2/(1 + (rho_i/rho_e)^(1/3))]^1,5            D_t = (passages x durée + ouverture)/24 h
    air neuf    Q = n V rho_i (h_e - h_i)/24 h                 n : renouvellements par jour (``infiltration`` = 'taux')
    internes    éclairage, personnes (272 - 6 T_int W par personne), ventilateurs, dégivrage, chacun avec ses heures par jour

``Q_mean`` : moyenne sur 24 h. ``Q_plant`` : puissance de la machine qui la fournit en ``hours_run`` heures par jour, marge
comprise. Un frigoporteur relié à ``Coolant_Inlet`` se réchauffe de Q_plant.

SOURCES (``references()``) : ASHRAE Refrigeration 2018, ch. 24, p. 24.1 à 24.7 ; Dincer 2003, p. 405 et 406.

VALIDATION (test/Reference/test_vb142_cold_room.py), calculé / publié
    ASHRAE Refrigeration 2018, Example 1, p. 24.3 : 100 kg de boeuf de 18 à -18 °C : 33 732 / 33 732 kJ.
    Dincer 2003, Example 6.1, p. 405 et 406 (kcal/h) : parois 9 922,5 / 9 922,5 ; produits 10 416,7 / 10 416,6 ; air 9 000 / 9 000 ;
        dégivrage 1 209,5 / 1 209 ; total 34 373 / 34 548 (-0,5 %) et machine sur 18 h 45 831 / 46 064 (-0,5 %). La source compte
        les ventilateurs, 1 250 W, pour 1 250 kcal/h ; avec sa valeur le total est retrouvé à 0,002 %. Son énoncé écrit 2,1
        renouvellements, son calcul 2,7 : 2,7 est pris ici.
    ASHRAE Refrigeration 2018, tables 9 et 10, p. 24.6 et 24.7 : 14 rapports sensible sur total, écart de -3,4 à +1,6 %.
    ASHRAE Refrigeration 2018, fig. 9, p. 24.6 : flux sensible d'une porte de 2,5 m, 10 lectures de la courbe, écart de -4 à -1 %.

LIMITES
    * Régime moyen sur la journée : ni inertie des parois et du stock, ni pointe horaire. Air extérieur constant.
    * Équation des portes : écart de masse volumique entre deux ambiances calmes ; courant d'air traversant non traité.
    * Le débit d'air neuf mécanique d'une chambre se donne en renouvellements par jour.
"""
import math

from AHU.air_humide import air_humide
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.Refrigeration._food_geometry import FoodError, not_negative, positive
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

G = 9.81
DAY = 24.0


class ColdRoomError(FoodError):
    """Donnée impossible pour le bilan de la chambre."""


def air_state(T, RH, P):
    """(enthalpie J/kg d'air sec, humidité kg/kg, masse volumique kg/m3) de l'air humide."""
    if RH is None or not 0 < RH <= 100:
        raise ColdRoomError('humidité relative : 0 à 100 %% exigée (reçu %r)' % (RH,))
    w = air_humide.Air_w(T_db=T, RH=RH, P=P)
    return air_humide.Air_h(T_db=T, w=w) * 1e3, w / 1e3, air_humide.Air_rho_hum(T_db=T, RH=RH, P=P)


def doorway_flow(area, height, rho_i, rho_e, dh):
    """Charge (W) d'une porte ouverte en permanence, régime établi (Gosney et Olama, ASHRAE éq. 15)."""
    if rho_i <= rho_e:
        raise ColdRoomError("portes : l'air de la chambre doit être plus dense que l'air voisin")
    Fm = (2 / (1 + (rho_i / rho_e) ** (1 / 3))) ** 1.5
    return 0.221 * area * dh * rho_i * math.sqrt(1 - rho_e / rho_i) * math.sqrt(G * height) * Fm


class Object:
    INTERFACE = {
        'titre': 'Chambre froide (bilan frigorifique)', 'entrees': ['Coolant_Inlet'], 'sorties': ['Coolant_Outlet'],
        'parametres': [
            {'k': 'length', 'l': 'Longueur intérieure', 'u': 'm', 'defaut': None},
            {'k': 'width', 'l': 'Largeur intérieure', 'u': 'm', 'defaut': None},
            {'k': 'height', 'l': 'Hauteur intérieure', 'u': 'm', 'defaut': None},
            {'k': 'A_env', 'l': "Surface d'enveloppe (vide = six faces)", 'u': 'm2', 'defaut': None},
            {'k': 'T_in', 'l': 'Température de la chambre', 'u': '°C', 'defaut': None},
            {'k': 'RH_in', 'l': 'Humidité relative de la chambre', 'u': '%', 'defaut': 90.0},
            {'k': 'T_out', 'l': 'Température extérieure', 'u': '°C', 'defaut': None},
            {'k': 'RH_out', 'l': 'Humidité relative extérieure', 'u': '%', 'defaut': 50.0},
            {'k': 'P', 'l': 'Pression atmosphérique', 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'dT_sun', 'l': 'Majoration moyenne pour le soleil', 'u': 'K', 'defaut': 0.0},
            {'k': 'x_ins', 'l': "Épaisseur d'isolant", 'u': 'm', 'defaut': None},
            {'k': 'k_ins', 'l': "Conductivité de l'isolant", 'u': 'W/m/K', 'defaut': None},
            {'k': 'h_in', 'l': 'Coefficient de surface intérieur', 'u': 'W/m2/K', 'defaut': 9.1},
            {'k': 'h_out', 'l': 'Coefficient de surface extérieur', 'u': 'W/m2/K', 'defaut': 9.1},
            {'k': 'U', 'l': "Coefficient d'enveloppe (vide = calculé)", 'u': 'W/m2/K', 'defaut': None},
            {'k': 'm_product', 'l': 'Masse de produit entrée par jour', 'u': 'kg', 'defaut': 0.0},
            {'k': 't_product', 'l': 'Durée de mise en température', 'u': 'h', 'defaut': 24.0},
            {'k': 'T_product_in', 'l': "Température d'entrée du produit", 'u': '°C', 'defaut': None},
            {'k': 'T_product_out', 'l': 'Température finale du produit (vide = chambre)', 'u': '°C', 'defaut': None},
            {'k': 'T_freeze', 'l': 'Début de congélation du produit (vide = sans congélation)', 'u': '°C', 'defaut': None},
            {'k': 'L_f', 'l': 'Chaleur latente du produit', 'u': 'J/kg', 'defaut': 0.0},
            {'k': 'c_1', 'l': 'Chaleur massique avant congélation', 'u': 'J/kg/K', 'defaut': None},
            {'k': 'c_2', 'l': 'Chaleur massique du produit congelé', 'u': 'J/kg/K', 'defaut': None},
            {'k': 'm_pack', 'l': "Masse d'emballage par jour", 'u': 'kg', 'defaut': 0.0},
            {'k': 'c_pack', 'l': "Chaleur massique de l'emballage", 'u': 'J/kg/K', 'defaut': 0.0},
            {'k': 'm_stored', 'l': 'Masse stockée qui respire', 'u': 'kg', 'defaut': 0.0},
            {'k': 'q_resp', 'l': 'Chaleur de respiration', 'u': 'W/kg', 'defaut': 0.0},
            {'k': 'air_changes', 'l': 'Renouvellements par jour (infiltration = taux)', 'u': '1/j', 'defaut': 0.0},
            {'k': 'q_air', 'l': "Chaleur par m3 d'air entré (vide = calculée)", 'u': 'J/m3', 'defaut': None},
            {'k': 'door_width', 'l': 'Largeur de porte', 'u': 'm', 'defaut': None},
            {'k': 'door_height', 'l': 'Hauteur de porte', 'u': 'm', 'defaut': None},
            {'k': 'passages', 'l': 'Passages par jour', 'u': '1/j', 'defaut': 0.0},
            {'k': 't_passage', 'l': "Durée d'ouverture par passage", 'u': 's', 'defaut': 20.0},
            {'k': 't_open', 'l': 'Porte laissée ouverte par jour', 'u': 'min', 'defaut': 0.0},
            {'k': 'D_f', 'l': "Facteur d'écoulement de la porte", 'u': '', 'defaut': 0.8},
            {'k': 'E_door', 'l': 'Efficacité de la protection de porte', 'u': '', 'defaut': 0.0},
            {'k': 'P_light', 'l': 'Éclairage', 'u': 'W', 'defaut': 0.0},
            {'k': 'h_light', 'l': "Éclairage, heures par jour", 'u': 'h', 'defaut': 24.0},
            {'k': 'n_people', 'l': 'Personnes', 'u': '', 'defaut': 0.0},
            {'k': 'h_people', 'l': 'Présence, heures par jour', 'u': 'h', 'defaut': 24.0},
            {'k': 'q_person', 'l': 'Chaleur par personne (vide = 272 - 6 T)', 'u': 'W', 'defaut': None},
            {'k': 'P_fan', 'l': 'Ventilateurs et machines', 'u': 'W', 'defaut': 0.0},
            {'k': 'h_fan', 'l': 'Ventilateurs, heures par jour', 'u': 'h', 'defaut': 24.0},
            {'k': 'P_defrost', 'l': 'Dégivrage, chaleur laissée dans la chambre', 'u': 'W', 'defaut': 0.0},
            {'k': 'h_defrost', 'l': 'Dégivrage, heures par jour', 'u': 'h', 'defaut': 0.0},
            {'k': 'margin', 'l': 'Marge', 'u': '', 'defaut': 0.0},
            {'k': 'hours_run', 'l': 'Marche de la machine par jour', 'u': 'h', 'defaut': 24.0}],
        'choix': [{'k': 'infiltration', 'l': "Entrée d'air", 'options': ['taux', 'portes'], 'defaut': 'taux'}],
        'resultats': [
            {'k': 'Q_mean', 'l': 'Charge moyenne sur 24 h', 'u': 'W'},
            {'k': 'Q_plant', 'l': 'Puissance de la machine', 'u': 'W'},
            {'k': 'Q_walls', 'l': 'Parois', 'u': 'W'},
            {'k': 'Q_product', 'l': 'Produits (moyenne sur 24 h)', 'u': 'W'},
            {'k': 'Q_product_peak', 'l': 'Produits pendant la mise en température', 'u': 'W'},
            {'k': 'Q_air', 'l': "Entrée d'air", 'u': 'W'},
            {'k': 'Q_air_sensible', 'l': "Entrée d'air, part sensible", 'u': 'W'},
            {'k': 'R_s', 'l': "Rapport sensible sur total de l'air", 'u': ''},
            {'k': 'm_frost', 'l': "Eau déposée par l'air", 'u': 'kg/j'},
            {'k': 'Q_internal', 'l': 'Éclairage, personnes, ventilateurs', 'u': 'W'},
            {'k': 'Q_defrost', 'l': 'Dégivrage', 'u': 'W'},
            {'k': 'U_env', 'l': "Coefficient d'enveloppe", 'u': 'W/m2/K'},
            {'k': 'T_coolant_out', 'l': 'Température de retour du frigoporteur', 'u': '°C'}],
        'exemple_entrees': [{'fluide': 'INCOMP::MEG-40%', 'debit_kg_s': 5.0, 't_c': -10.0, 'p_bar': 3.0}]}

    def __init__(self):
        self.Timestamp = None
        self.Coolant_Inlet, self.Coolant_Outlet = FluidPort(), FluidPort()
        for p in self.INTERFACE['parametres'] + self.INTERFACE['choix']:
            setattr(self, p['k'], p['defaut'])
        clear_results(self)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        if self.infiltration not in ('taux', 'portes'):
            raise ColdRoomError("infiltration : 'taux' ou 'portes' (reçu %r)" % (self.infiltration,))
        positive(length=self.length, width=self.width, height=self.height, P=self.P, hours_run=self.hours_run)
        not_negative(margin=self.margin, dT_sun=self.dT_sun)
        for k in ('hours_run', 'h_light', 'h_people', 'h_fan', 'h_defrost', 't_product'):
            if not 0 <= getattr(self, k) <= DAY:
                raise ColdRoomError('%s : 0 à 24 h par jour (reçu %r)' % (k, getattr(self, k)))
        if not self.T_in < self.T_out:
            raise ColdRoomError('il faut T_in < T_out (reçu %g et %g °C)' % (self.T_in, self.T_out))
        self._walls()
        self._products()
        self._air()
        q_person = 272 - 6 * self.T_in if self.q_person is None else self.q_person      # ASHRAE éq. 10
        not_negative(P_light=self.P_light, n_people=self.n_people, P_fan=self.P_fan, P_defrost=self.P_defrost, q_person=q_person)
        self.Q_internal = (self.P_light * self.h_light + self.n_people * q_person * self.h_people + self.P_fan * self.h_fan) / DAY
        self.Q_defrost = self.P_defrost * self.h_defrost / DAY
        self.Q_mean = self.Q_walls + self.Q_product + self.Q_air + self.Q_internal + self.Q_defrost
        self.Q_plant = self.Q_mean * (1 + self.margin) * DAY / self.hours_run
        self._coolant()
        self.df = build_df(self, {
            'Parois (kW)': self.Q_walls / 1e3, 'Produits (kW)': self.Q_product / 1e3, "Entrée d'air (kW)": self.Q_air / 1e3,
            'Internes (kW)': self.Q_internal / 1e3, 'Dégivrage (kW)': self.Q_defrost / 1e3, 'Charge moyenne (kW)': self.Q_mean / 1e3,
            'Puissance de la machine (kW)': self.Q_plant / 1e3, 'Rapport sensible/total air': self.R_s,
            "Eau déposée (kg/j)": self.m_frost, 'Retour frigoporteur (°C)': self.T_coolant_out})

    def _walls(self):
        A = self.A_env
        if A is None:
            A = 2 * (self.length * self.width + (self.length + self.width) * self.height)
        if self.U is not None:
            self.U_env = self.U
        else:
            positive(x_ins=self.x_ins, k_ins=self.k_ins, h_in=self.h_in, h_out=self.h_out)
            self.U_env = 1 / (1 / self.h_in + self.x_ins / self.k_ins + 1 / self.h_out)
        positive(A_env=A, U=self.U_env)
        self.Q_walls = self.U_env * A * (self.T_out + self.dT_sun - self.T_in)

    def _products(self):
        not_negative(m_product=self.m_product, m_pack=self.m_pack, c_pack=self.c_pack, m_stored=self.m_stored, q_resp=self.q_resp)
        energy = 0.0
        if self.m_product or self.m_pack:
            T1, T3, Tf = self.T_product_in, self.T_product_out, self.T_freeze
            T3 = self.T_in if T3 is None else T3
            if not T3 < T1:
                raise ColdRoomError('il faut T_product_out < T_product_in (reçu %g et %g °C)' % (T3, T1))
            positive(t_product=self.t_product)
            if self.m_product:
                energy = self.m_product * product_heat(T1, T3, Tf, self.L_f, self.c_1, self.c_2)
            energy += self.m_pack * self.c_pack * (T1 - T3)
        resp = self.m_stored * self.q_resp
        self.Q_product = energy / (DAY * 3600) + resp
        self.Q_product_peak = energy / (self.t_product * 3600) + resp if self.t_product else resp

    def _air(self):
        he, we, rho_e = air_state(self.T_out, self.RH_out, self.P)
        hi, wi, rho_i = air_state(self.T_in, self.RH_in, self.P)
        if not he > hi:
            raise ColdRoomError("l'enthalpie de l'air extérieur doit dépasser celle de la chambre")
        if self.infiltration == 'taux':
            not_negative(air_changes=self.air_changes)
            volume = self.air_changes * self.length * self.width * self.height / (DAY * 3600)          # m3/s
            self.Q_air = volume * (rho_i * (he - hi) if self.q_air is None else self.q_air)
        else:
            positive(door_width=self.door_width, door_height=self.door_height, D_f=self.D_f)
            not_negative(passages=self.passages, t_passage=self.t_passage, t_open=self.t_open)
            D_t = (self.passages * self.t_passage + 60 * self.t_open) / (3600 * DAY)                    # éq. 17
            if D_t > 1 + 1e-9 or not 0 <= self.E_door < 1:
                raise ColdRoomError("porte ouverte plus de 24 h par jour, ou E_door hors de 0 à 1")
            self.Q_air = (doorway_flow(self.door_width * self.door_height, self.door_height, rho_i, rho_e, he - hi)
                          * D_t * self.D_f * (1 - self.E_door))
        dry = air_humide.Air_h(T_db=self.T_out, w=wi * 1e3) * 1e3
        self.R_s = (dry - hi) / (he - hi)
        self.Q_air_sensible = self.R_s * self.Q_air
        self.m_frost = max(0.0, self.Q_air / (he - hi) * (we - wi) * DAY * 3600)

    def _coolant(self):
        a, b = self.Coolant_Inlet, self.Coolant_Outlet
        if a.fluid is None or a.h is None or a.P is None:
            return
        positive(**{'Coolant_Inlet.F': a.F})
        T = ThermoPropsSI('T', 'P', a.P, 'H', a.h, a.fluid) - 273.15
        if not T < self.T_in:
            raise ColdRoomError('frigoporteur à %.1f °C : plus chaud que la chambre à %.1f °C' % (T, self.T_in))
        b.fluid, b.P, b.F, b.h = a.fluid, a.P, a.F, a.h + self.Q_plant / a.F
        T_out = ThermoPropsSI('T', 'P', b.P, 'H', b.h, b.fluid) - 273.15
        if not T_out < self.T_in:
            raise ColdRoomError('retour du frigoporteur à %.1f °C, au-dessus de la chambre à %.1f °C : augmenter son débit'
                                % (T_out, self.T_in))
        self.T_coolant_out = T_out


def product_heat(T1, T3, T_freeze, L_f, c_1, c_2):
    """Chaleur à retirer (J/kg) de T1 à T3, congélation comprise si T3 < T_freeze (ASHRAE éq. 5 à 8)."""
    if T_freeze is None or T3 >= T_freeze:
        positive(c_1=c_1)
        return c_1 * (T1 - T3)
    positive(c_2=c_2)
    if T1 <= T_freeze:                                            # produit reçu déjà congelé
        return c_2 * (T1 - T3)
    positive(c_1=c_1, L_f=L_f)
    return c_1 * (T1 - T_freeze) + L_f + c_2 * (T_freeze - T3)


def references():
    from ThermodynamicCycles.References import cite
    return [cite('ashrae_refrigeration_2018', chapter='24', page='24.1 à 24.7', note='éq. 1 à 17, tables 7, 9 et 10, Example 1'),
            cite('dincer_2003', chapter='6', page='405 et 406', note='Example 6.1')]
