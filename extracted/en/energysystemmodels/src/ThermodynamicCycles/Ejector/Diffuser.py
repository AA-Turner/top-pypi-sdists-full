"""Diffuser -- diffuseur d'ejecteur (Modelica Ejector.Diffuser).

Recompresse le melange post-choc en convertissant l'energie cinetique en
pression. Sortie supposee au repos (v_out = 0).

Equations :
    h_b - h_a = v_3^2 / 2                              (bilan energie : E_kin -> enthalpie)
    h_es - h_a = epsilon_d * (h_b - h_a)               (rendement isentropique inverse)
    h_es = h(P_b, S_a)                                 (etat isentropique)

Convention Python :
    Inlet  -> port_a (entree post-choc, vitesse v_3)
    Outlet -> port_b (sortie au repos, recompresse)
    v_3 : vitesse entree (input, OBLIGATOIRE)

Corrections du 28/09/2026 :
* `v_3` n'a plus de valeur par defaut (100 m/s etaient utilises en silence
  quand un chainage manuel oubliait de recopier la vitesse du melangeur) :
  absent, il leve `ValueError` ;
* la recherche de `P_out` ne bascule plus, sur n'importe quelle erreur, vers
  la formule incompressible `P_a + rho.v_3^2/2.epsilon_d` : un echec leve
  `RuntimeError` en nommant la cause ;
* `Outlet.T` est calcule (`Outlet.calculate_properties()`).

VALIDATION (test/ThermodynamicCycles/test_diffuser_moran_2003.py, 07/12/2026)
---------------------------------------------------------------------------
Moran, Shapiro, Munson & DeWitt, *Introduction to Thermal Systems
Engineering* (2003) (`moran_2003`), Example 9.6 p. 313-314 (turbojet ideal),
relu sur la page : diffuseur ISENTROPE amenant l'air au repos (V1 = 0),
11,8 lbf/in.2, 430 degR, 909,3 ft/s -> h1 - ha = 119,2 - 102,7 = 16,5 Btu/lb,
p1 = 19,79 lbf/in.2 (Table T-9E, pr). Mesure avec epsilon_d = 1 (air reel
CoolProp) : dh 16,51 Btu/lb, p1 19,845 lbf/in.2 (+0,28 % : gaz parfait et
interpolation de table dans le livre). Le rendement epsilon_d < 1 n'a pas
d'exemple chiffre publie dans la bibliotheque : la loi
h_es - h_a = epsilon_d (h_b - h_a) reste NON VALIDEE numeriquement.
Scene PyqtSimulator « Diffuseur de turboreacteur (Moran 2003 ex. 9.6) »
(famille « 1 - Cycles thermodynamiques »), noeud existant.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from scipy.optimize import brentq
import pandas as pd


class Object:
    INTERFACE = {'titre': "Diffuseur d'éjecteur", 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'epsilon_d', 'l': 'Rendement du diffuseur', 'u': '', 'defaut': 0.7}, {'k': 'v_3', 'l': "Vitesse d'entrée", 'u': 'm/s', 'defaut': 100.0}], 'choix': [], 'resultats': [{'k': 'P_out', 'l': 'Pression de sortie', 'u': 'Pa'}, {'k': 'h_es', 'l': 'Enthalpie isentropique de sortie', 'u': 'J/kg'}]}

    def __init__(self):
        self.Timestamp = None

        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        self.epsilon_d = 0.7          # rendement diffuseur
        self.v_3 = None               # vitesse entree (m/s), obligatoire

        # Sorties
        self.h_es = None              # enthalpie isentropique sortie
        self.P_out = None             # pression de sortie calculee
        self.df = []

    def calculate(self):
        fluid = self.Inlet.fluid
        P_a = self.Inlet.P
        h_a = self.Inlet.h
        m = self.Inlet.F if self.Inlet.F is not None else 0.0
        manquants = [nom for nom, val in (("Inlet.fluid", fluid),
                                          ("Inlet.P", P_a), ("Inlet.h", h_a),
                                          ("v_3 (vitesse d'entree, m/s)", self.v_3))
                     if val is None]
        if manquants:
            raise ValueError(
                "Diffuser : entree(s) obligatoire(s) non renseignee(s) : %s."
                % ", ".join(manquants))

        # Bilan energie (port_b au repos)
        h_b = h_a + 0.5 * self.v_3 ** 2

        # Enthalpie isentropique correspondante (compression)
        S_a = ThermoPropsSI('S', 'P', P_a, 'H', h_a, fluid)
        self.h_es = h_a + self.epsilon_d * (h_b - h_a)

        # Trouver P_b tel que h(P_b, S_a) = h_es (compression isentropique amenant a h_es)
        # h_es > h_a -> P_b > P_a
        def f(P):
            return ThermoPropsSI('H', 'P', P, 'S', S_a, fluid) - self.h_es
        if self.h_es <= h_a:
            # v_3 = 0 (ou epsilon_d = 0) : aucune recompression
            self.P_out = P_a
        else:
            # encadrement : P_a (h=h_a) jusqu'a 10*P_a, elargi au besoin
            P_lo = P_a
            P_hi = 10.0 * P_a
            try:
                for _ in range(20):
                    if f(P_hi) > 0:
                        break
                    P_hi *= 2.0
                else:
                    raise RuntimeError(
                        "aucune pression jusqu'a %.4g Pa n'atteint h_es" % P_hi)
                self.P_out = brentq(f, P_lo, P_hi, xtol=10.0)
            except Exception as exc:
                # Plus de repli silencieux sur la formule incompressible.
                raise RuntimeError(
                    "Diffuser : pression de sortie introuvable par compression "
                    "isentrope (fluide %r, P_a = %.6g Pa, h_es = %.6g J/kg) : %s"
                    % (fluid, P_a, self.h_es, exc)) from exc

        self.Outlet.fluid = fluid
        self.Outlet.P = self.P_out
        self.Outlet.h = h_b
        self.Outlet.F = m
        self.Outlet.calculate_properties()

        self.df = pd.DataFrame(
            {'Diffuser': [self.Timestamp, fluid, m, self.v_3,
                          P_a / 1e5, self.P_out / 1e5,
                          self.epsilon_d, h_a / 1000.0, h_b / 1000.0]},
            index=['Timestamp', 'fluid', 'F_kgs', 'v3_ms',
                   'Pa_bar', 'Pb_bar', 'eps_d', 'ha_kJkg', 'hb_kJkg'])
