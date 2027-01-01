# -*- coding: utf-8 -*-
"""Durée de séchage d'un produit en couche (séchoir à plateaux) : vitesse constante puis décroissante.

Teneurs en eau X en kg d'eau par kg de solide SEC. X_c : teneur critique, X_e : teneur d'équilibre.

    X > X_c           vitesse constante R_c = -(m_s/A) dX/dt
    X_e < X <= X_c    vitesse décroissante linéaire R = R_c (X - X_e)/(X_c - X_e)
    tau = m_s (X_c - X_e)/(A R_c)                              constante de temps du produit
    t_constant = tau (X_in - X_c)/(X_c - X_e) ; t_falling = tau ln[(X_c - X_e)/(X_out - X_e)]

``rate_from`` dit d'où vient la vitesse :
    vitesse          R_c donnée (essai de séchage) ;
    transfert        R_c = h (T_air - T_wb)/L(T_wb), h de l'éq. 24.11 (air parallèle à la surface,
                     h = 8,8 G^0,8/De^0,2, Re 2 600 à 22 000) ou 24.12 (air perpendiculaire,
                     h = 24,2 G^0,37, 0,9 à 4,5 m/s) ; G à la température de film ;
    essai            tau calé sur la durée d'un essai fait dans les mêmes conditions (même couche, même air) ;
    constante_temps  tau donnée. X_c vide : pas de période constante, X - X_e décroît en exp(-t/tau).

SOURCES (``references()``) : Coulson & Richardson vol. 2 2002, § 16.3.2, éq. 16.10 à 16.14, p. 907 et 908 ;
McCabe, Smith & Harriott 2001, éq. 24.10 à 24.22, p. 785 à 790 ; Mujumdar 2006, éq. T10.5 ;
Perry 2008, éq. 12-62 et 12-63, p. 12-70.

VALIDATION (test/Reference/test_vb105_dryer_design.py), calculé / publié
    Coulson & Richardson 2002, Example 16.1, p. 909 : 23,95 / 23,9 ks (essai de 15 ks transposé).
    Couper 2010, Example 9.2, p. 225 : sable, 16,8 à 0,5 % : 6,41 / 6,42 h.
    McCabe 2001, Example 24.1, p. 786 et 787 : h 28,1 / 28,2 W/m2/K ; R_c 0,378 / 0,379 lb/ft2/h ;
        durée 2,65 / 2,64 h.
    Perry 2008, Example 22, p. 12-70, table 12-26 : 2,78 / 2,78 h à vitesse constante, 5,98 / 5,98 h à vitesse
        décroissante (R_c d'un séchoir à paroi chauffante, donnée).
    Dincer & Zamfirescu 2015, Example 3.2, p. 150 et 151 : 8,80 / 8,89 h (-1,0 %) ; la source arrondit la
        constante 0,0526 à 0,052 avant de s'en servir.

LIMITES : conditions d'air constantes sur toute la surface ; rayonnement et conduction par le plateau
    négligés ; teneurs X_c et X_e sans valeur par défaut (données du produit, X_c dépend de l'épaisseur) ;
    pas de séchage traversant ni de diffusion interne. Une vitesse mesurée ne se transpose pas à une autre
    épaisseur.
"""
import math

from AHU.air_humide import air_humide
from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI
from ThermodynamicCycles.SolidsHandling._units import SolidsHandlingError as DryerError
from ThermodynamicCycles.SolidsHandling._units import clear_results, not_negative, positive
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

RATE_FROM = ('vitesse', 'transfert', 'essai', 'constante_temps')


def reduced_times(X_in, X_out, X_e, X_c=None):
    """(t_constant/tau, t_falling/tau). ``X_c=None`` : vitesse décroissante dès le départ."""
    not_negative(X_e=X_e)
    positive(X_in=X_in, X_out=X_out)
    if not X_e < X_out < X_in:
        raise DryerError("il faut X_e < X_out < X_in (reçu %g, %g, %g) ; l'équilibre X_e ne s'atteint qu'en un "
                         "temps infini" % (X_e, X_out, X_in))
    if X_c is None:
        return 0.0, math.log((X_in - X_e) / (X_out - X_e))
    if not X_c > X_e:
        raise DryerError('il faut X_c > X_e (reçu %g et %g)' % (X_c, X_e))
    constant = max(0.0, X_in - max(X_out, X_c)) / (X_c - X_e)
    falling = math.log((min(X_in, X_c) - X_e) / (X_out - X_e)) if X_out < X_c else 0.0
    return constant, falling


def convective_rate(T_air_degC, T_wb_degC, u_air, D_e=None, flow='parallele', P=101325.0):
    """(h en W/m2/K, R_c en kg/m2/s), McCabe 2001 éq. 24.11 à 24.13, p. 785."""
    positive(u_air=u_air, P=P)
    if T_air_degC is None or T_wb_degC is None or not T_wb_degC < T_air_degC:
        raise DryerError("bulbe humide %r et température d'air %r : il faut T_wb < T_air, sinon rien ne s'évapore"
                         % (T_wb_degC, T_air_degC))
    w = air_humide.Air_w(T_db=T_air_degC, T_wb=T_wb_degC, P=P)
    if w < 0:
        raise DryerError("bulbe humide %.1f °C impossible pour de l'air à %.1f °C (humidité négative)"
                         % (T_wb_degC, T_air_degC))
    T_film = (T_air_degC + T_wb_degC) / 2
    # densité par kg d'air humide, constantes ASHRAE du module air_humide
    Ra, Rv = air_humide.R_AIR_SEC_ASHRAE, air_humide.R_VAPEUR_ASHRAE
    W = w / 1000
    G = u_air * P * (1 + W) / ((T_film + 273.15) * (Ra + W * Rv))
    if flow == 'parallele':
        positive(D_e=D_e)
        Re = G * D_e / ThermoPropsSI('V', 'T', T_film + 273.15, 'P', P, 'Air')
        if not 2600 <= Re <= 22000:
            raise DryerError("Re = %.0f hors du domaine de l'éq. 24.11 (2 600 à 22 000)" % Re)
        h = 8.8 * G ** 0.8 / D_e ** 0.2
    elif flow == 'perpendiculaire':
        if not 0.9 <= u_air <= 4.5:
            raise DryerError("vitesse %.2f m/s hors du domaine de l'éq. 24.12 (0,9 à 4,5 m/s)" % u_air)
        h = 24.2 * G ** 0.37
    else:
        raise DryerError('écoulement %r : parallele ou perpendiculaire' % (flow,))
    T = T_wb_degC + 273.15
    latent = ThermoPropsSI('H', 'T', T, 'Q', 1, 'Water') - ThermoPropsSI('H', 'T', T, 'Q', 0, 'Water')
    return h, h * (T_air_degC - T_wb_degC) / latent


class Object:
    INTERFACE = {
        'titre': 'Durée de séchage (vitesse constante puis décroissante)', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'X_in', 'l': 'Teneur en eau initiale (base sèche)', 'u': 'kg/kg', 'defaut': None},
            {'k': 'X_out', 'l': 'Teneur en eau finale (base sèche)', 'u': 'kg/kg', 'defaut': None},
            {'k': 'X_c', 'l': 'Teneur en eau critique (base sèche)', 'u': 'kg/kg', 'defaut': None},
            {'k': 'X_e', 'l': "Teneur en eau d'équilibre (base sèche)", 'u': 'kg/kg', 'defaut': None},
            {'k': 'm_s', 'l': 'Masse de solide sec', 'u': 'kg', 'defaut': None},
            {'k': 'A', 'l': 'Surface de séchage', 'u': 'm2', 'defaut': None},
            {'k': 'R_c', 'l': 'Vitesse de séchage constante (mode vitesse)', 'u': 'kg/m2/s', 'defaut': None},
            {'k': 'T_air_degC', 'l': "Température de l'air (mode transfert)", 'u': '°C', 'defaut': None},
            {'k': 'T_wb_degC', 'l': 'Température de bulbe humide (mode transfert)', 'u': '°C', 'defaut': None},
            {'k': 'u_air', 'l': "Vitesse de l'air (mode transfert)", 'u': 'm/s', 'defaut': None},
            {'k': 'D_e', 'l': "Diamètre équivalent du canal d'air (air parallèle)", 'u': 'm', 'defaut': None},
            {'k': 'P', 'l': 'Pression', 'u': 'Pa', 'defaut': 101325.0},
            {'k': 't_test', 'l': "Durée de l'essai (mode essai)", 'u': 's', 'defaut': None},
            {'k': 'X_in_test', 'l': "Teneur en eau initiale de l'essai", 'u': 'kg/kg', 'defaut': None},
            {'k': 'X_out_test', 'l': "Teneur en eau finale de l'essai", 'u': 'kg/kg', 'defaut': None},
            {'k': 'tau_product', 'l': 'Constante de temps du produit (mode constante_temps)', 'u': 's',
             'defaut': None}],
        'choix': [
            {'k': 'rate_from', 'l': 'Origine de la vitesse de séchage',
             'options': ['vitesse', 'transfert', 'essai', 'constante_temps'], 'defaut': 'vitesse'},
            {'k': 'flow', 'l': "Direction de l'air", 'options': ['parallele', 'perpendiculaire'],
             'defaut': 'parallele'}],
        'resultats': [
            {'k': 't_constant', 'l': 'Durée à vitesse constante', 'u': 's'},
            {'k': 't_falling', 'l': 'Durée à vitesse décroissante', 'u': 's'},
            {'k': 't_total', 'l': 'Durée de séchage', 'u': 's'},
            {'k': 'tau', 'l': 'Constante de temps du produit', 'u': 's'},
            {'k': 'R_c_used', 'l': 'Vitesse de séchage constante', 'u': 'kg/m2/s'},
            {'k': 'h', 'l': "Coefficient d'échange de l'air", 'u': 'W/m2/K'},
            {'k': 'm_evap', 'l': 'Eau évaporée', 'u': 'kg'}]}

    def __init__(self):
        self.Timestamp = None
        self.X_in = self.X_out = self.X_c = self.X_e = self.m_s = self.A = self.R_c = None
        self.T_air_degC = self.T_wb_degC = self.u_air = self.D_e = None
        self.P = 101325.0
        self.t_test = self.X_in_test = self.X_out_test = self.tau_product = None
        self.rate_from, self.flow = 'vitesse', 'parallele'
        self.df = []

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        if self.rate_from not in RATE_FROM:
            raise DryerError('rate_from %r : %s' % (self.rate_from, ', '.join(RATE_FROM)))
        by_rate = self.rate_from in ('vitesse', 'transfert')
        if by_rate and self.X_c is None:
            raise DryerError('X_c : teneur critique à renseigner, la vitesse constante ne vaut que jusque-là')
        constant, falling = reduced_times(self.X_in, self.X_out, self.X_e, self.X_c)
        h = rate = None
        if by_rate:
            positive(m_s=self.m_s, A=self.A)
            if self.rate_from == 'vitesse':
                positive(R_c=self.R_c)
                rate = self.R_c
            else:
                h, rate = convective_rate(self.T_air_degC, self.T_wb_degC, self.u_air, self.D_e, self.flow, self.P)
            tau = self.m_s * (self.X_c - self.X_e) / (self.A * rate)
        else:
            if self.rate_from == 'essai':
                positive(t_test=self.t_test)
                tau = self.t_test / sum(reduced_times(self.X_in_test, self.X_out_test, self.X_e, self.X_c))
            else:
                positive(tau_product=self.tau_product)
                tau = self.tau_product
            if self.X_c is not None and self.m_s and self.A:
                rate = self.m_s * (self.X_c - self.X_e) / (self.A * tau)
        self.tau, self.h, self.R_c_used = tau, h, rate
        self.t_constant, self.t_falling = tau * constant, tau * falling
        self.t_total = self.t_constant + self.t_falling
        self.m_evap = self.m_s * (self.X_in - self.X_out) if self.m_s else None
        self.df = build_df(self, {
            'Durée à vitesse constante (h)': self.t_constant / 3600,
            'Durée à vitesse décroissante (h)': self.t_falling / 3600, 'Durée totale (h)': self.t_total / 3600,
            'Constante de temps (h)': tau / 3600,
            'Vitesse constante (kg/m2/h)': None if rate is None else rate * 3600,
            "Coefficient d'échange (W/m2/K)": h, 'Eau évaporée (kg)': self.m_evap})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('coulson_richardson_vol2_2002', section='16.3.2', page='907 à 909', note='Example 16.1'),
            cite('mccabe_smith_harriott_2001', chapter='24', page='785 à 790', note='Example 24.1'),
            cite('couper_2010', section='9.2', page='225', note='Example 9.2'),
            cite('perry_2008', chapter='12', table='12-26', page='12-70 et 12-71', note='Example 22'),
            cite('mujumdar_2006', chapter='5', table='5.10', note='éq. T10.5'),
            cite('dincer_zamfirescu_2015', chapter='3', page='150 et 151', note='Example 3.2')]
