# -*- coding: utf-8 -*-
"""Séchoir rotatif à tambour (« rotary dryer ») existant : temps de séjour, charge et chaleur échangeable.

Tambour incliné à releveurs, chauffé par le gaz qui le traverse. Ce n'est pas le cylindre chauffé à la vapeur
sur lequel sèche un film (« drum dryer » de la littérature anglaise).

Temps de séjour, deux corrélations au choix (S = tan alpha, pente en m/m ; N en tr/s ; + à contre-courant,
- à co-courant pour l'entraînement par le gaz) :
    friedman_marshall   tau = 0,35 L/(S D N^0,9) ± 118 B L G/F,  B = 5/dp^0,5 (dp en µm)
    matchett_baker      tau = 1,1 L/(N D [S (K_grav + a) ± U_d/(K_fl (g D)^0,5)])     (Perry éq. 12-99)
                        U_d = c µ U t_f/(rho_p dp²), c = 7,45e-4 Re^2,2 (Re <= 220) ou 125 au-delà
                        t_f = K_fall (2 D/(g cos alpha))^0,5 ; tau_S/tau_G = (K_fl/N)(g/D)^0,5
                        K_grav = 1, K_fl = 0,4 et K_fall = 1 (Perry p. 12-75 et 12-76)
Charge : m = tau F ; taux de remplissage = m/(rho_bulk V).
Chaleur : Q = Ua V dT_m, Ua = K_ua G'^0,67/D (G' = débit de gaz / section du tambour vide, kg/m2/s).

SOURCES (``references()``) : AIChE Equipment Testing Procedure 2006, éq. 19 à 20, p. 29, § 702, p. 31 ;
Perry 2008, éq. 12-97 à 12-108, p. 12-75 à 12-77.

VALIDATION (test/Reference/test_vb105_dryer_design.py), calculé / publié
    AIChE 2006, § 802 et 702, p. 31 à 37 : séchoir de 3,35 x 18,3 m, contre-courant : temps de séjour
        5 996 / 5 967 s (+0,5 %), charge 17 533 / 17 448 kg, remplissage 17,0 / 16,9 % ;
        Ua 182 / 182 W/m3/K ; chaleur pour 51 K 1 499 kW, mesurée 1 507 kW.
    Perry 2008, Example 23, p. 12-76 et 12-77 : temps de vol 0,554 / 0,554 s ; Re 1 111 / 1 100 ;
        U_d 0,332 / 0,332 m/s ; tau_S/tau_G 25,6 / 25,6 ; séjour total 1 010 / 1 010 s.
        ÉCART : tau/L 39,7 / 30 s/m (+32 %), donc longueur 25,4 / 34,2 m. L'expression imprimée,
        1,1/(0,04 x 1,5)/[tan 4° (1 + 2,5) + 0,332/(0,4 (9,81 x 1,5)^0,5)], vaut 39,7 et non 30 : erreur de
        calcul de la source. Le cas suivant confirme l'éq. 12-99.
    Perry 2008, p. 12-75, séchoir industriel de Saeman et Mitchell (1,83 x 10,67 m) : tau_S/tau_G 11,6 / 12 ;
        tau/L 36,5 s/m par l'éq. 12-99, 36,4 s/m par les vitesses publiées et l'éq. 12-93 (U_P2 imprimée
        -0,02 m/s, lue +0,02 : le texte dit que cette phase parcourt le double de la phase en vol).

LIMITES : corrélations empiriques, à recaler sur un essai (Perry compare des Ua dans un rapport de 1 à 17,
    table 12-31). L'éq. 19 de l'AIChE imprime 0,3 ; son exemple et la forme anglaise (0,23 min) donnent 0,35,
    retenu ici. Tambours sans releveurs, à tubes de vapeur ou à persiennes : non traités.
    ``a_dense`` (1 à 4) n'a pas de valeur par défaut.
"""
import math

from ThermodynamicCycles.SolidsHandling._units import SolidsHandlingError as DryerError
from ThermodynamicCycles.SolidsHandling._units import clear_results, positive
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

G_PERRY = 9.81                    # m/s2, valeur de l'Example 23
SIGN = {'contre-courant': 1, 'co-courant': -1}


def volumetric_coefficient(G_flux, D, K_ua=250.0):
    """Ua en W/m3/K. K_ua : 250 (Coulson & Richardson p. 931), 250 à 350 selon les releveurs (AIChE p. 31)."""
    positive(G_flux=G_flux, D=D, K_ua=K_ua)
    return K_ua * G_flux ** 0.67 / D


def friedman_marshall(D, L, slope, N, d_p, gas_to_solid, flow):
    """Temps de séjour (s), AIChE 2006 éq. 19 ; N en tr/s, d_p en m, rapport des débits gaz / produit."""
    drag = 118 * 5 / math.sqrt(d_p * 1e6) * L * gas_to_solid
    tau = 0.35 * L / (slope * D * N ** 0.9) + SIGN[flow] * drag
    if tau <= 0:
        raise DryerError("temps de séjour négatif : l'entraînement par le gaz à co-courant sort du domaine de la "
                         "corrélation de Friedman et Marshall ; essayer matchett_baker")
    return tau


def airborne_ratio(D, N, K_fl=0.4):
    """tau_S/tau_G, temps en couche dense / temps en vol, Perry éq. 12-97."""
    return K_fl / N * math.sqrt(G_PERRY / D)


def residence_per_length(D, N, slope, U_drag, a_dense, K_grav=1.0, K_fl=0.4):
    """tau/L (s/m), Perry éq. 12-99. U_drag > 0 à co-courant, < 0 à contre-courant."""
    advance = slope * (K_grav + a_dense) + U_drag / (K_fl * math.sqrt(G_PERRY * D))
    if advance <= 0:
        raise DryerError("le gaz à contre-courant retient le produit : il n'avance plus ; augmenter la pente ou "
                         "réduire la vitesse du gaz")
    return 1.1 / (N * D * advance)


def drag_velocity(D, slope, u_gas, d_p, rho_p, rho_gas, mu_gas, K_fall=1.0):
    """(U_d en m/s, temps de vol en s, Re), Perry éq. 12-106 à 12-108."""
    t_f = K_fall * math.sqrt(2 * D / (G_PERRY * math.cos(math.atan(slope))))
    Re = u_gas * d_p * rho_gas / mu_gas
    factor = 7.45e-4 * Re ** 2.2 if Re <= 220 else 125.0
    return factor * mu_gas * u_gas * t_f / (rho_p * d_p ** 2), t_f, Re


class Object:
    INTERFACE = {
        'titre': 'Séchoir rotatif à tambour (temps de séjour, charge, échange)', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'D', 'l': 'Diamètre intérieur du tambour', 'u': 'm', 'defaut': None},
            {'k': 'L', 'l': 'Longueur du tambour', 'u': 'm', 'defaut': None},
            {'k': 'slope', 'l': 'Pente du tambour', 'u': 'm/m', 'defaut': None},
            {'k': 'N_rpm', 'l': 'Vitesse de rotation', 'u': 'tr/min', 'defaut': None},
            {'k': 'm_product', 'l': 'Débit de produit séché', 'u': 'kg/s', 'defaut': None},
            {'k': 'm_gas', 'l': 'Débit de gaz', 'u': 'kg/s', 'defaut': None},
            {'k': 'd_p', 'l': 'Diamètre des particules', 'u': 'm', 'defaut': None},
            {'k': 'rho_bulk', 'l': 'Masse volumique du produit en vrac', 'u': 'kg/m3', 'defaut': None},
            {'k': 'rho_p', 'l': 'Masse volumique des particules (matchett_baker)', 'u': 'kg/m3', 'defaut': None},
            {'k': 'rho_gas', 'l': 'Masse volumique du gaz (matchett_baker)', 'u': 'kg/m3', 'defaut': None},
            {'k': 'mu_gas', 'l': 'Viscosité du gaz (matchett_baker)', 'u': 'Pa.s', 'defaut': None},
            {'k': 'a_dense', 'l': 'Nombre de vitesse en couche dense, 1 à 4 (matchett_baker)', 'u': '',
             'defaut': None},
            {'k': 'K_ua', 'l': "Coefficient de l'échange volumique (250 à 350)", 'u': 'SI', 'defaut': 250.0},
            {'k': 'dT_m', 'l': 'Écart moyen de température gaz-produit (vide = chaleur non calculée)', 'u': 'K',
             'defaut': None}],
        'choix': [
            {'k': 'model', 'l': 'Corrélation du temps de séjour', 'options': ['friedman_marshall', 'matchett_baker'],
             'defaut': 'friedman_marshall'},
            {'k': 'flow', 'l': 'Sens du gaz', 'options': ['co-courant', 'contre-courant'], 'defaut': 'co-courant'}],
        'resultats': [
            {'k': 'tau', 'l': 'Temps de séjour', 'u': 's'},
            {'k': 'tau_airborne', 'l': 'Temps passé en vol (matchett_baker)', 'u': 's'},
            {'k': 'tau_dense', 'l': 'Temps passé en couche dense (matchett_baker)', 'u': 's'},
            {'k': 'holdup', 'l': 'Charge de produit', 'u': 'kg'},
            {'k': 'fill', 'l': 'Taux de remplissage', 'u': '-'},
            {'k': 'Ua', 'l': "Coefficient d'échange volumique", 'u': 'W/m3/K'},
            {'k': 'Q', 'l': 'Chaleur échangeable', 'u': 'W'}]}

    def __init__(self):
        self.Timestamp = None
        self.D = self.L = self.slope = self.N_rpm = self.m_product = self.m_gas = self.d_p = self.rho_bulk = None
        self.rho_p = self.rho_gas = self.mu_gas = self.a_dense = self.dT_m = None
        self.K_ua = 250.0
        self.model, self.flow = 'friedman_marshall', 'co-courant'
        self.df = []

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        positive(D=self.D, L=self.L, slope=self.slope, N_rpm=self.N_rpm, m_product=self.m_product,
                 m_gas=self.m_gas, d_p=self.d_p, rho_bulk=self.rho_bulk)
        if self.flow not in SIGN:
            raise DryerError('sens du gaz %r : co-courant ou contre-courant' % (self.flow,))
        N, section = self.N_rpm / 60, math.pi * self.D ** 2 / 4
        t_air = t_dense = None
        if self.model == 'friedman_marshall':
            tau = friedman_marshall(self.D, self.L, self.slope, N, self.d_p, self.m_gas / self.m_product, self.flow)
        elif self.model == 'matchett_baker':
            positive(rho_p=self.rho_p, rho_gas=self.rho_gas, mu_gas=self.mu_gas, a_dense=self.a_dense)
            U_d = drag_velocity(self.D, self.slope, self.m_gas / self.rho_gas / section, self.d_p, self.rho_p,
                                self.rho_gas, self.mu_gas)[0]
            tau = self.L * residence_per_length(self.D, N, self.slope, -SIGN[self.flow] * U_d, self.a_dense)
            t_air = tau / (1 + airborne_ratio(self.D, N))
            t_dense = tau - t_air
        else:
            raise DryerError('corrélation %r : friedman_marshall ou matchett_baker' % (self.model,))
        holdup = tau * self.m_product
        fill = holdup / self.rho_bulk / (section * self.L)
        if fill >= 1:
            raise DryerError('charge de %.0f kg : plus que le volume du tambour (remplissage %.0f %%)'
                             % (holdup, 100 * fill))
        Ua = volumetric_coefficient(self.m_gas / section, self.D, self.K_ua)
        Q = None
        if self.dT_m is not None:
            positive(dT_m=self.dT_m)
            Q = Ua * section * self.L * self.dT_m
        self.tau, self.tau_airborne, self.tau_dense = tau, t_air, t_dense
        self.holdup, self.fill, self.Ua, self.Q = holdup, fill, Ua, Q
        self.df = build_df(self, {
            'Temps de séjour (min)': tau / 60, 'dont en vol (s)': t_air, 'Charge de produit (kg)': holdup,
            'Remplissage (%)': 100 * fill,
            # plage de service des tambours à releveurs, AIChE 2006 § 604.3 p. 29
            'Remplissage entre 5 et 17,5 %': 'oui' if 0.05 <= fill <= 0.175 else 'non',
            'Ua (W/m3/K)': Ua, 'Chaleur échangeable (kW)': None if Q is None else Q / 1000})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('aiche_rotary_dryers_2006', section='604, 702 et 802', page='29 à 37'),
            cite('perry_2008', chapter='12', page='12-72 à 12-77', note='Example 23'),
            cite('coulson_richardson_vol2_2002', section='16.5.4', page='927 à 931')]
