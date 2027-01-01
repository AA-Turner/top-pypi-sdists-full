"""Mixing_Chamber -- chambre de melange d'ejecteur (Modelica Ejector.Mixing_Chamber).

Recoit le flux primaire (depuis Nozzle, vitesse v_1) et le flux secondaire
(au repos, port_b) et produit un melange post-onde de choc (sortie port_c).

Equations :
    Conservation quantite de mouvement (avec rendement de melange) :
        (m_a + m_b) * v_2 = epsilon_m * m_a * v_1
    Conservation energie :
        (m_a + m_b) * (h_2 + v_2^2/2) = m_a * (h_a + v_1^2/2) + m_b * h_b
    Choc normal (Mach >1 -> <1) avec correlation gaz parfait :
        v_3 / v_2 = ... (eq Rankine-Hugoniot simplifiee)
    Bilan energie post-choc :
        h_3 = h_2 + v_2^2/2 - v_3^2/2

Pour la simplicite (le modele Modelica utilise des correlations gaz parfait
non triviales), nous utilisons une approche pragmatique :
    - Conservation simple : v_3 = v_2 (pas de choc explicite, pertes via epsilon_m)
    - h_3 = h_2 (recuperation totale d'energie cinetique au diffuseur)

Convention Python :
    Inlet_primary    -> port_a (vient de Nozzle, vitesse v_1)
    Inlet_secondary  -> port_b (au repos)
    Outlet           -> port_c (sortie melangee, vitesse v_3 vers Diffuser)

Corrections du 28/09/2026 : `v_1` n'a plus de valeur par defaut (100 m/s
etaient utilises en silence quand un chainage manuel oubliait de recopier la
vitesse de la tuyere) : absent, il leve `ValueError`. `Outlet.T` est calcule
(`Outlet.calculate_properties()`).

Option `mixing_model='constant_area'` (24/12/2026) -- le défaut
`'constant_pressure'` reste le calcul ci-dessus, au bit près.
    Mélange à section constante de Li et Groll (2005) reformulé par R. Gicquel,
    *Energy Systems* (2011), § 7.9.3 p. 267, éq. 7.9.14 à 7.9.16. Les deux flux
    arrivent DÉTENDUS à la même pression P_b (`Inlet_primary.P`), avec leurs
    vitesses `v_1` et `v_secondary` ; la section de mélange est la somme des
    deux sections de passage. Par kg de mélange (a = section / débit total) :
        quantité de mouvement (7.9.14) : P_b.a + J = P_mix.a + C_mix
                                         J = epsilon_m (m_a v_1 + m_b v_s) / m_c
        énergie (7.9.15)               : h_mix + C_mix^2/2 = enthalpie totale
        masse (7.9.16)                 : v_mix(P_mix, h_mix) = a.C_mix
    Une inconnue, P_mix, cherchée par balayage décroissant puis `brentq` ; s'il
    y a deux racines (avant et après le choc droit), la plus HAUTE est retenue
    (p. 267). Aucune racine : `ValueError`, pas de repli. Le résidu de
    l'équation de masse est publié (`residual`, relatif).
    `epsilon_m` : les équations du livre n'ont pas de frottement (cas publié :
    « Friction factor » = 1). Il multiplie ici la quantité de mouvement entrante,
    comme dans le modèle par défaut ; epsilon_m < 1 n'est PAS VALIDÉ (voir la
    section VALIDATION de `Ejector.py`).
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI
from CoolProp.CoolProp import PropsSI
from scipy.optimize import brentq
import pandas as pd

#: Modèles de mélange ; le premier est le défaut (calcul historique).
MIXING_MODELS = ('constant_pressure', 'constant_area')


def _total_enthalpy(m_a, h_a, v_a, m_b, h_b, v_b):
    """Enthalpie totale du mélange (J/kg) : chaque flux entre avec son énergie
    cinétique. Avec `v_b = 0.0`, vaut au bit près le bilan historique
    `(m_a (h_a + v_a^2/2) + m_b h_b) / (m_a + m_b)`."""
    return (m_a * (h_a + 0.5 * v_a ** 2) + m_b * (h_b + 0.5 * v_b ** 2)) / (m_a + m_b)


class Object:
    INTERFACE = {
        'titre': "Chambre de mélange d'éjecteur",
        'entrees': ['Inlet_primary', 'Inlet_secondary'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'epsilon_m', 'l': 'Rendement de mélange', 'u': '-', 'defaut': 0.8},
            {'k': 'v_1', 'l': "Vitesse primaire à l'entrée", 'u': 'm/s', 'defaut': 100.0},
        ],
        'resultats': [
            {'k': 'm_total', 'l': 'Débit total', 'u': 'kg/s'},
            {'k': 'v_2', 'l': 'Vitesse du mélange', 'u': 'm/s'},
            {'k': 'v_3', 'l': 'Vitesse après le choc', 'u': 'm/s'},
            {'k': 'h_2', 'l': 'Enthalpie du mélange', 'u': 'J/kg'},
        ],
    }

    def __init__(self):
        self.Timestamp = None

        self.Inlet_primary = FluidPort()
        self.Inlet_secondary = FluidPort()
        self.Outlet = FluidPort()

        self.epsilon_m = 0.8          # rendement de melange
        self.v_1 = None               # vitesse primaire entree (m/s), obligatoire
                                      # (Ejector la recopie depuis la tuyere)
        # 'constant_pressure' (défaut) ou 'constant_area' (Gicquel 2011 § 7.9.3). Réglé par
        # `Ejector`, ou par le nœud « Chambre de mélange » seul, qui demande alors `v_secondary`.
        self.mixing_model = MIXING_MODELS[0]
        self.v_secondary = None       # vitesse du flux entraîné (m/s), 'constant_area' seulement

        # Sorties
        self.v_2 = None               # vitesse melange post-meeting
        self.v_3 = None               # vitesse melange post-choc
        self.m_total = None
        self.h_2 = None
        # Sorties du mélange à section constante (None avec le modèle par défaut)
        self.A_primary = None         # section de passage du flux moteur (m2)
        self.A_secondary = None       # section de passage du flux entraîné (m2)
        self.A_mix = None             # section de mélange (m2)
        self.residual = None          # résidu relatif de l'équation de masse (7.9.16)
        self.df = []

    def calculate(self):
        fluid = self.Inlet_primary.fluid
        m_a = self.Inlet_primary.F if self.Inlet_primary.F is not None else 0.0
        m_b = self.Inlet_secondary.F if self.Inlet_secondary.F is not None else 0.0
        h_a = self.Inlet_primary.h
        h_b = self.Inlet_secondary.h
        P_b = self.Inlet_secondary.P
        if self.v_1 is None:
            raise ValueError(
                "Mixing_Chamber : v_1 (vitesse du flux primaire en sortie de "
                "tuyere, m/s) n'est pas renseignee -- la recopier depuis "
                "Nozzle.v_1.")
        if self.mixing_model not in MIXING_MODELS:
            raise ValueError(
                "Mixing_Chamber : mixing_model inconnu %r (%s)."
                % (self.mixing_model, " ou ".join(repr(m) for m in MIXING_MODELS)))
        self.A_primary = self.A_secondary = self.A_mix = self.residual = None

        m_c = m_a + m_b
        self.m_total = m_c

        if m_c < 1e-9:
            self.Outlet.fluid = fluid
            self.Outlet.P = P_b
            self.Outlet.h = h_b
            self.Outlet.F = 0.0
            self.v_2 = 0.0
            self.v_3 = 0.0
            self.Outlet.calculate_properties()
            return

        if self.mixing_model == 'constant_area':
            self._calculate_constant_area(fluid, m_a, m_b, h_a, h_b)
            return

        # Conservation quantite de mouvement
        self.v_2 = self.epsilon_m * m_a * self.v_1 / m_c

        # Conservation energie (avec energies cinetiques)
        # h_2 + v_2^2/2 = (m_a*(h_a + v_1^2/2) + m_b*h_b) / m_c
        E_total = _total_enthalpy(m_a, h_a, self.v_1, m_b, h_b, 0.0)
        self.h_2 = E_total - 0.5 * self.v_2 ** 2

        # Simplification : pas de choc explicite, on prend v_3 = v_2 et h_3 = h_2
        self.v_3 = self.v_2
        h_3 = self.h_2

        self.Outlet.fluid = fluid
        self.Outlet.P = P_b
        self.Outlet.h = h_3
        self.Outlet.F = m_c
        self.Outlet.calculate_properties()

        self.df = pd.DataFrame(
            {'Mixing_Chamber': [self.Timestamp, fluid, m_a, m_b, m_c,
                                self.v_1, self.v_2, self.v_3,
                                self.epsilon_m, P_b / 1e5]},
            index=['Timestamp', 'fluid', 'm_primary', 'm_secondary', 'm_total',
                   'v1_ms', 'v2_ms', 'v3_ms', 'eps_m', 'P_bar'])

    #: Balayage en pression du mélange à section constante : de la pression où
    #: la vitesse du mélange s'annule jusqu'à cette fraction de P_b, en N pas.
    _SCAN_LOW_FRACTION = 0.05
    _SCAN_STEPS = 400

    def _calculate_constant_area(self, fluid, m_a, m_b, h_a, h_b):
        """Mélange à section constante, Gicquel (2011) § 7.9.3, éq. 7.9.14 à 7.9.16."""
        P_b = self.Inlet_primary.P
        m_c = m_a + m_b
        if P_b is None or self.Inlet_secondary.P is None \
                or abs(self.Inlet_secondary.P - P_b) > 1e-9 * P_b:
            raise ValueError(
                "Mixing_Chamber (constant_area) : les deux flux doivent arriver "
                "détendus à la même pression P_b (primaire %r Pa, secondaire %r Pa)."
                % (P_b, self.Inlet_secondary.P))
        if not (m_a > 0.0 and self.v_1 > 0.0):
            raise ValueError(
                "Mixing_Chamber (constant_area) : le flux moteur doit avoir un débit "
                "et une vitesse positifs (F = %r kg/s, v_1 = %r m/s)." % (m_a, self.v_1))
        v_s = self.v_secondary
        if m_b > 0.0 and not (v_s is not None and v_s > 0.0):
            raise ValueError(
                "Mixing_Chamber (constant_area) : v_secondary (vitesse du flux "
                "entraîné détendu à P_b, m/s) doit être positive, reçu %r." % (v_s,))
        if m_b <= 0.0:
            v_s = 0.0

        # Sections de passage (éq. 7.9.11 et 7.9.13, multipliées par le débit total)
        self.A_primary = m_a / (ThermoPropsSI('D', 'P', P_b, 'H', h_a, fluid) * self.v_1)
        self.A_secondary = (m_b / (ThermoPropsSI('D', 'P', P_b, 'H', h_b, fluid) * v_s)
                            if m_b > 0.0 else 0.0)
        self.A_mix = self.A_primary + self.A_secondary
        a = self.A_mix / m_c
        momentum = self.epsilon_m * (m_a * self.v_1 + m_b * v_s) / m_c
        E_total = _total_enthalpy(m_a, h_a, self.v_1, m_b, h_b, v_s)

        def velocity(P):                    # éq. 7.9.14
            return (P_b - P) * a + momentum

        def mass_residual(P):               # éq. 7.9.16 avec 7.9.15, en m3/kg
            C = velocity(P)
            return 1.0 / ThermoPropsSI('D', 'P', P, 'H', E_total - 0.5 * C * C, fluid) - a * C

        # La vitesse s'annule à P_max : le résidu y vaut le volume massique (> 0).
        # On descend ; le premier changement de signe encadre la racine la plus haute.
        P_max = P_b + momentum / a
        P_low = self._SCAN_LOW_FRACTION * P_b
        P_mix = None
        P_prev, g_prev = None, None
        for i in range(1, self._SCAN_STEPS + 1):
            P = P_max - (P_max - P_low) * i / self._SCAN_STEPS
            try:
                g = mass_residual(P)
            except ValueError:              # état hors du domaine du fluide
                g = None
            if g is not None and g != g:    # nan
                g = None
            if g is not None and g_prev is not None and g * g_prev <= 0.0:
                P_mix = brentq(mass_residual, P, P_prev, xtol=1e-3, rtol=1e-12)
                break
            P_prev, g_prev = P, g
        if P_mix is None:
            raise ValueError(
                "Mixing_Chamber (constant_area) : aucune pression de mélange entre "
                "%.6g et %.6g Pa ne satisfait masse, quantité de mouvement et énergie "
                "(P_b = %.6g Pa, section %.6g m2, débit %.6g kg/s) -- l'éjecteur ne "
                "peut pas entraîner ce débit dans ces conditions."
                % (P_low, P_max, P_b, self.A_mix, m_c))

        C_mix = velocity(P_mix)
        self.v_2 = C_mix
        self.v_3 = C_mix
        self.h_2 = E_total - 0.5 * C_mix * C_mix
        self.residual = abs(mass_residual(P_mix)) / (a * C_mix)

        self.Outlet.fluid = fluid
        self.Outlet.P = P_mix
        self.Outlet.h = self.h_2
        self.Outlet.F = m_c
        self.Outlet.calculate_properties()

        self.df = pd.DataFrame(
            {'Mixing_Chamber': [self.Timestamp, fluid, m_a, m_b, m_c,
                                self.v_1, self.v_2, self.v_3,
                                self.epsilon_m, P_mix / 1e5]},
            index=['Timestamp', 'fluid', 'm_primary', 'm_secondary', 'm_total',
                   'v1_ms', 'v2_ms', 'v3_ms', 'eps_m', 'P_bar'])
