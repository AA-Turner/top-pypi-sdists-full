# -*- coding: utf-8 -*-
"""Colonne à garnissage donnée : engorgement, perte de charge et rétention (COMPORTEMENT).

Diamètre, hauteur et garnissage sont connus ; le calcul rend la part de l'engorgement, la perte de charge du gaz et
la rétention de liquide. Modèle de Stichlmair, Bravo et Fair, délégué à ``fluids.packed_tower`` ; seules les
éq. 14 et 15 (rétention, que ``fluids`` ne rend pas) sont écrites ici. Au-delà de l'engorgement : refus.

``flood_fraction`` = u / u(engorgement) à débit de liquide constant. Dimensionnement : ``PackedColumnDesign`` ;
hauteur : ``PackedBedHeight``.

SOURCE (``references()``) : Stichlmair, Bravo et Fair 1989, éq. 5 à 18, table 1 p. 22, exemple p. 27 et 28.

VALIDATION (test/Reference/test_vb146_packed_column.py), calculé / publié
    Annexe A, p. 27 et 28 (selles de Berl 25 mm, gaz 0,4 m/s et 5 kg/m3, liquide 5e-3 m/s et 1200 kg/m3) :
        perte de charge sèche 236,81 / 236,81 Pa/m ; arrosée 539,88 / 539,81 Pa/m ; vitesse d'engorgement
        0,639 / 0,64 m/s ; part de l'engorgement 0,626 / 0,625.

LIMITES
    * Corrélation de rétention établie sur air-eau ; vérifiée jusqu'à 5 mPa.s (refus au-delà si ``mu_liquid`` est
      donnée) ; tension superficielle non prise en compte (p. 23).
    * Aucun transfert de matière ni de chaleur : les sorties raccordées gardent composition et enthalpie.
    * Constantes de garnissage de la table 1 ; pour un autre garnissage, saisir a, porosité, C1, C2 et C3.
"""
import math

from Separation._packing import (
    PackedColumnError, check_viscosity, copy_outlets, flood_velocity, holdup, packing_data,
    positive, pressure_drop, read_streams)
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus


class Object:
    INTERFACE = {
        'titre': 'Colonne à garnissage', 'entrees': ['Gas_Inlet', 'Liquid_Inlet'],
        'sorties': ['Gas_Outlet', 'Liquid_Outlet'],
        'parametres': [
            {'k': 'D', 'l': 'Diamètre de la colonne', 'u': 'm', 'defaut': None},
            {'k': 'H', 'l': 'Hauteur de garnissage', 'u': 'm', 'defaut': None},
            {'k': 'm_gas', 'l': 'Débit de gaz (si entrée non reliée)', 'u': 'kg/s', 'defaut': None},
            {'k': 'rho_gas', 'l': 'Masse volumique du gaz', 'u': 'kg/m3', 'defaut': None},
            {'k': 'mu_gas', 'l': 'Viscosité du gaz', 'u': 'Pa.s', 'defaut': None},
            {'k': 'm_liquid', 'l': 'Débit de liquide (si entrée non reliée)', 'u': 'kg/s', 'defaut': None},
            {'k': 'rho_liquid', 'l': 'Masse volumique du liquide', 'u': 'kg/m3', 'defaut': None},
            {'k': 'mu_liquid', 'l': 'Viscosité du liquide (contrôle du domaine)', 'u': 'Pa.s', 'defaut': None},
            {'k': 'a_packing', 'l': 'Surface spécifique (personnalise)', 'u': 'm2/m3', 'defaut': None},
            {'k': 'voidage', 'l': 'Porosité (personnalise)', 'u': '', 'defaut': None},
            {'k': 'C1', 'l': 'Constante C1 (personnalise)', 'u': '', 'defaut': None},
            {'k': 'C2', 'l': 'Constante C2 (personnalise)', 'u': '', 'defaut': None},
            {'k': 'C3', 'l': 'Constante C3 (personnalise)', 'u': '', 'defaut': None}],
        'choix': [{'k': 'packing', 'l': 'Garnissage', 'options': [
                'Montz B1-300', 'Montz B1-200', 'Montz B1-100', 'Gempak 2A', 'Gempak 3A',
                'Mellapak 250Y plastique', 'Mellapak 250Y metal', 'Sulzer BX',
                'Raschig ceramique 10 mm (472 m2/m3)', 'Raschig ceramique 10 mm (327 m2/m3)',
                'Raschig ceramique 15 mm (314 m2/m3)', 'Raschig ceramique 15 mm (264 m2/m3)',
                'Raschig ceramique 30 mm', 'Raschig ceramique 35 mm', 'Pall ceramique 25 mm (192 m2/m3)',
                'Pall ceramique 25 mm (219 m2/m3)', 'Pall ceramique 35 mm (139 m2/m3)',
                'Pall ceramique 35 mm (165 m2/m3)', 'Reflux Rings ceramique 50 mm',
                'Hiflow ceramique 20 mm', 'Selle de Berl 15 mm', 'Selle de Berl 25 mm',
                'Selle de Berl 35 mm', 'Selle Intalox ceramique 20 mm', 'Selle Intalox ceramique 25 mm',
                'Selle Intalox ceramique 35 mm', 'Selle torique 25 mm', 'Selle torique 50 mm',
                'Raschig metal 12 mm', 'Raschig metal 15 mm', 'Pall metal 25 mm', 'Pall metal 35 mm',
                'Bialecki metal 25 mm', 'Nutter metal 50 mm', 'Cascade Mini Rings metal 25 mm',
                'Supersaddles metal 25 mm', 'Pall plastique 90 mm', 'NSW plastique 25 mm',
                'Leva plastique 1', 'Leva plastique 2', 'personnalise'],
                   'defaut': 'Pall metal 25 mm'}],
        'resultats': [
            {'k': 'u_gas', 'l': 'Vitesse superficielle du gaz', 'u': 'm/s'},
            {'k': 'u_liquid', 'l': 'Vitesse superficielle du liquide', 'u': 'm/s'},
            {'k': 'u_flood', 'l': "Vitesse du gaz à l'engorgement", 'u': 'm/s'},
            {'k': 'flood_fraction', 'l': "Part de l'engorgement", 'u': ''},
            {'k': 'dP_dry_m', 'l': 'Perte de charge à sec', 'u': 'Pa/m'},
            {'k': 'dP_m', 'l': 'Perte de charge arrosée', 'u': 'Pa/m'},
            {'k': 'dP', 'l': 'Perte de charge du garnissage', 'u': 'Pa'},
            {'k': 'holdup', 'l': 'Rétention de liquide', 'u': 'm3/m3'},
            {'k': 'F_factor', 'l': 'Facteur F du gaz', 'u': 'm/s (kg/m3)^0,5'}]}

    def __init__(self):
        self.Timestamp = None
        self.Gas_Inlet, self.Liquid_Inlet = FluidPort(), FluidPort()
        self.Gas_Outlet, self.Liquid_Outlet = FluidPort(), FluidPort()
        self.packing = 'Pall metal 25 mm'
        self.D = self.H = None
        self.m_gas = self.rho_gas = self.mu_gas = self.m_liquid = self.rho_liquid = self.mu_liquid = None
        self.a_packing = self.voidage = self.C1 = self.C2 = self.C3 = None
        self.df = []

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        positive(D=self.D, H=self.H)
        check_viscosity(self.mu_liquid)
        packing = packing_data(self)
        m_g, rho_g, mu_g, m_l, rho_l = read_streams(self)
        S = math.pi * self.D ** 2 / 4
        u_g, u_l = m_g / rho_g / S, m_l / rho_l / S
        u_f = flood_velocity(u_l, rho_g, rho_l, mu_g, packing)
        if u_g >= u_f:
            raise PackedColumnError('colonne engorgée : gaz à %.3g m/s, engorgement à %.3g m/s' % (u_g, u_f))
        dry, wet = pressure_drop(u_g, u_l, rho_g, rho_l, mu_g, packing)
        self.u_gas, self.u_liquid, self.u_flood, self.flood_fraction = u_g, u_l, u_f, u_g / u_f
        self.dP_dry_m, self.dP_m, self.dP = dry, wet, wet * self.H
        self.holdup = holdup(u_l, wet, rho_l, packing)
        self.F_factor = u_g * math.sqrt(rho_g)
        copy_outlets(self, self.dP)
        self.df = build_df(self, {
            'Garnissage': self.packing, 'Vitesse du gaz (m/s)': u_g, "Vitesse d'engorgement (m/s)": u_f,
            "Part de l'engorgement": self.flood_fraction, 'Perte de charge (Pa/m)': wet,
            'Perte de charge (Pa)': self.dP, 'Rétention (m3/m3)': self.holdup})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('stichlmair_1989', table='1', page='22 et 27-28', note='éq. 5 à 18, annexe A')]
