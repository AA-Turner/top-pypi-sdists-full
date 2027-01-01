# -*- coding: utf-8 -*-
"""Compteur d'énergie thermique, eau ou vapeur : débit, P, T -> puissance et énergie.

    Q = m (h_aller - h_retour)          E = Q x durée

``Inlet`` = aller (départ d'eau chaude, ou vapeur), ``Return`` = retour (eau, ou condensat).
Le débit vrai est ``Inlet.F``. Si le compteur n'est pas compensé en masse volumique
(``rho_spec`` donnée), le débit AFFICHÉ s'en écarte (``steam_metering.density_error``) et la
puissance affichée avec lui.

Incertitude : ``measurement_uncertainty.propagate`` sur le signal de débit, P, T aller et T retour.
Les enthalpies et la masse volumique sont relues autour du point de mesure (l'effet de P sur rho
et h de la vapeur est donc compris). En vapeur saturée, seule P est lue : T en découle.
``r_T`` = corrélation des deux sondes appariées (biais commun), 0 à 1.

SOURCES (``references()``) : Çengel et Ghajar 2015, ex. 11-3 et 11-4 (bilan) ; Spirax Sarco
2005, bloc 4.4 (compensation) ; Neuilly 1999 et Priel 1999 (propagation, k = 2).

VALIDATION (test/Reference/test_vb104_metering.py)
    Çengel et Ghajar 2015, ex. 11-4, p. 668 (eau, 1,2 kg/s, 20 à 80 °C) : 301,2 / 301 kW.
    Çengel et Ghajar 2015, ex. 11-3, p. 667 et 668 (vapeur condensée à 30 °C, 1087/2431 kg/s) :
        1086,5 / 1087 kW.
    Spirax Sarco 2005, ex. 4.4.2 et 4.4.3 : l'erreur d'affichage de l'énergie reprend celle du
        débit, +14,4 % (vortex) et +7,0 % (déprimogène).
    Incertitude (recoupement ANALYTIQUE, pas publié), débit 1 %, sondes 0,1 K, DT 60 K, k = 2 :
        2,0550 % / 2,0548 % ; sondes totalement corrélées : 2,0000 %.

LIMITES
    * L'incertitude d'une chaîne COMPLÈTE débit + P + T n'est comparée à aucun exemple publié
      (aucun trouvé) : la propagation est validée seule, ici elle est recoupée à la formule
      analytique de Q = m cp DT.
    * Condensat non rendu ou partiellement rendu : non traité (un seul débit).
    * Classes d'exactitude EN 1434 absentes : la norme n'est pas dans la bibliothèque.
"""
import math

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.Metering.measurement_uncertainty import Component, propagate
from ThermodynamicCycles.Metering.steam_metering import density_error, exponent
from ThermodynamicCycles.results_frame import build_df, vider_si_refus


class ThermalEnergyMeterError(ValueError):
    """Donnée impossible ou cas non traité par le compteur d'énergie."""


class Object:
    INTERFACE = {'titre': 'Compteur d\'énergie thermique', 'entrees': ['Inlet', 'Return'], 'sorties': [], 'parametres': [{'k': 'duration_h', 'l': 'Durée de comptage', 'u': 'h', 'defaut': 1.0}, {'k': 'rho_spec', 'l': 'Masse volumique de réglage (compteur non compensé)', 'u': 'kg/m3', 'defaut': None}, {'k': 'u_flow', 'l': 'Incertitude-type relative du signal de débit', 'u': '', 'defaut': None}, {'k': 'u_T', 'l': 'Incertitude-type d\'une sonde de température', 'u': 'K', 'defaut': None}, {'k': 'u_P', 'l': 'Incertitude-type de la pression aller', 'u': 'Pa', 'defaut': 0.0}, {'k': 'r_T', 'l': 'Corrélation des deux sondes', 'u': '', 'defaut': 0.0}, {'k': 'k', 'l': 'Facteur d\'élargissement', 'u': '', 'defaut': 2.0}], 'choix': [{'k': 'principle', 'l': 'Principe du débitmètre', 'options': ['massique', 'vitesse', 'deprimogene'], 'defaut': 'vitesse'}], 'resultats': [{'k': 'Q_dot', 'l': 'Puissance vraie', 'u': 'W'}, {'k': 'Q_indicated', 'l': 'Puissance affichée', 'u': 'W'}, {'k': 'energy_kWh', 'l': 'Énergie affichée', 'u': 'kWh'}, {'k': 'error', 'l': 'Erreur de l\'affichage (fraction du vrai)', 'u': ''}, {'k': 'U_Q', 'l': 'Incertitude élargie sur la puissance affichée', 'u': 'W'}, {'k': 'U_Q_rel', 'l': 'Incertitude élargie relative', 'u': ''}], 'exemple_entrees': [{'fluide': 'Water', 'debit_kg_s': 1.2, 't_c': 80.0, 'p_bar': 3.0}, {'fluide': 'Water', 'debit_kg_s': 1.2, 't_c': 20.0, 'p_bar': 3.0}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet, self.Return = FluidPort(), FluidPort()
        self.duration_h = 1.0
        self.principle = 'vitesse'
        self.rho_spec = None
        self.u_flow = self.u_T = None
        self.u_P, self.r_T, self.k = 0.0, 0.0, 2.0
        self.uncertainty = None
        self.U_Q = self.U_Q_rel = None
        self.df = []

    @vider_si_refus
    def calculate(self):
        a, r = self.Inlet, self.Return
        if None in (a.P, a.h, a.F, r.P, r.h):
            raise ThermalEnergyMeterError("P, h de l'aller et du retour et débit d'aller exigés")
        if a.fluid != r.fluid:
            raise ThermalEnergyMeterError("fluides différents à l'aller et au retour")
        if not (a.F > 0 and self.duration_h > 0):
            raise ThermalEnergyMeterError('débit et durée > 0 exigés')
        if self.principle == 'massique':
            if self.rho_spec is not None:
                raise ThermalEnergyMeterError('un débitmètre massique ne se règle pas sur une masse volumique')
            n = 0.0
        else:
            n = exponent(self.principle)
        rho = ThermoPropsSI('D', 'P', a.P, 'H', a.h, a.fluid)
        self.error = 0.0 if self.rho_spec is None else density_error(self.rho_spec, rho, self.principle)
        self.Q_dot = a.F * (a.h - r.h)
        self.Q_indicated = self.Q_dot * (1 + self.error)
        self.energy_kWh = self.Q_indicated * self.duration_h / 1000.0
        self.uncertainty = self.U_Q = self.U_Q_rel = None
        if self.u_flow is not None or self.u_T is not None:
            self._uncertainty(n if self.rho_spec is None else 0.0, rho)
        self.df = build_df(self, {
            'Puissance vraie (kW)': self.Q_dot / 1000, 'Puissance affichée (kW)': self.Q_indicated / 1000,
            'Erreur (%)': 100 * self.error, 'Énergie affichée (kWh)': self.energy_kWh,
            'Incertitude élargie (kW)': None if self.U_Q is None else self.U_Q / 1000,
            'Incertitude élargie (%)': None if self.U_Q_rel is None else 100 * self.U_Q_rel})

    def _uncertainty(self, n, rho0):
        a, r = self.Inlet, self.Return
        if self.u_flow is None or self.u_T is None:
            raise ThermalEnergyMeterError('u_flow et u_T sont à donner ensemble')
        if not 0 <= self.r_T <= 1:
            raise ThermalEnergyMeterError('r_T entre 0 et 1')
        if not self.Q_indicated > 0:
            raise ThermalEnergyMeterError('puissance <= 0 : incertitude relative sans objet')
        fl, m0 = a.fluid, a.F * (1 + self.error)
        x = ThermoPropsSI('Q', 'P', a.P, 'H', a.h, fl)
        saturated = 0.0 <= x <= 1.0
        T_a, T_r = (ThermoPropsSI('T', 'P', p.P, 'H', p.h, fl) for p in (a, r))
        x_r = ThermoPropsSI('Q', 'P', r.P, 'H', r.h, fl)
        # Condensat à saturation : son enthalpie est lue à T sur la courbe de bulle
        def h_return(T):
            return (ThermoPropsSI('H', 'T', T, 'Q', x_r, fl) if 0.0 <= x_r <= 1.0
                    else ThermoPropsSI('H', 'P', r.P, 'T', T, fl))

        def model(s, P, T_a, T_r):
            state = ('P', P, 'Q', x) if saturated else ('P', P, 'T', T_a)
            m = s * m0 * (ThermoPropsSI('D', *state, fl) / rho0) ** n
            return m * (ThermoPropsSI('H', *state, fl) - h_return(T_r))

        probes = {'T_r': self.u_T} if saturated else {'T_a': self.u_T, 'T_r': self.u_T}
        own, shared = math.sqrt(1 - self.r_T), math.sqrt(self.r_T)
        comps = [Component('débit', {'s': self.u_flow}), Component('pression', {'P': self.u_P}),
                 Component('sondes, part propre', {t: own * u for t, u in probes.items()}),
                 Component('sondes, part commune', {t: shared * u for t, u in probes.items()}, common=True)]
        self.uncertainty = propagate(model, dict(s=1.0, P=a.P, T_a=T_a, T_r=T_r), comps, k=self.k)
        self.U_Q = self.uncertainty.U
        self.U_Q_rel = self.U_Q / self.Q_indicated


def references():
    from ThermodynamicCycles.References import cite
    return [cite('cengel_2015', chapter=11, page='667 et 668', note='ex. 11-3 et 11-4'),
            cite('spirax_sarco_2005', chapter='4.4', page='4.4.6 à 4.4.8'),
            cite('priel_1999', section='2.4', page='R 285-8', note='k = 2')]
