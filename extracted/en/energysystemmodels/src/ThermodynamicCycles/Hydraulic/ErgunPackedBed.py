"""ErgunPackedBed -- lit poreux / packed bed (Idelchik, section 8).

Implémente la relation de type Ergun rappelée dans le handbook (eq 8.7/8.8):
    zeta = [360(1-eps)^2/(eps^3 Re1) + B'(1-eps)/eps^3] * (l0/del)
avec:
    Re1 = w1 * del / nu,  del = phi1 * dgr

Puis:
    DeltaP = zeta * rho * w1^2 / 2

OPTION A_lam (08/12/2026) : la constante visqueuse 360 d'Idel'chik (8.8) est
devenue l'attribut ``A_lam`` (defaut 360.0, calcul inchange bit pour bit). Avec
A_lam = 300 et B' = 3,5, la relation est EXACTEMENT celle d'Ergun (1952) telle
que l'ecrit Towler & Sinnott (2022), eq. 15.28 :
    dP/L = 150 (1-eps)^2/eps^3 . mu u/d^2 + 1,75 (1-eps)/eps^3 . rho u^2/d
(360/2 = 180 contre 150 ; B'/2 = 0,9 a 2,0 contre 1,75).

VALIDATION (test/ThermodynamicCycles/Hydraulic/test_ergun_towler_sinnott_2022.py, 08/12/2026)
------------------------------------------------------------------------------------------
Towler & Sinnott, *Chemical Engineering Design*, 3e ed. (2022)
(`towler_sinnott_2022`), Example 15.4, lit R150, p. 552 (PDF p. 548), relu
sur la page : billes de 1,588 mm, eps = 0,4, lit de 1,262 m, diametre
1,829 m, debit de sortie 10 151 m3/h, rho = 4,37 kg/m3, mu = 1,65e-5 Pa.s
(Table 15.8 p. 551) -> u = 1,073 m/s, dP = 73 027 Pa (0,73 bar).
Rejoue avec A_lam = 300, B' = 3,5 et un fluide de SUBSTITUTION de meme rho et
mu (hydrogene a 723,89 K et 135,293 bar : seules rho et mu entrent dans la
relation) : u = 1,0732 m/s, dP = 73 104 Pa, +0,10 % (u arrondi a 1,073
dans l'ouvrage).
Avec les constantes d'Idel'chik par defaut (A_lam = 360, B' = 1,8), le meme
lit donne 42 723 Pa, soit -41,5 % : ecart ENTRE CORRELATIONS, documente, non
corrige (Idel'chik annonce lui-meme +-20 a 35 %, p. 582).
"""

import math
import pandas as pd

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.results_frame import finalize_df, stamp


class Object(TwoPortPressureMixin):
    INTERFACE = {
        'titre': 'Lit poreux (Ergun / Idelchik)',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'd_hyd', 'l': 'Diamètre de la conduite', 'u': 'm', 'defaut': 0.1},
            {'k': 'epsilon_prime', 'l': 'Porosité du lit', 'u': '-', 'defaut': 0.4},
            {'k': 'dgr', 'l': 'Taille moyenne des grains', 'u': 'm', 'defaut': 0.01},
            {'k': 'phi1', 'l': 'Coefficient de forme des grains', 'u': '-', 'defaut': 1.0},
            {'k': 'Bprime', 'l': 'Constante inertielle (1,8 lisse ; 4,0 rugueux)', 'u': '-', 'defaut': 1.8},
            {'k': 'A_lam', 'l': 'Constante visqueuse (360 Idelchik ; 300 Ergun)', 'u': '-', 'defaut': 360.0},
            {'k': 'l0', 'l': 'Épaisseur du lit', 'u': 'm', 'defaut': 0.5},
        ],
        'resultats': [
            {'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'},
            {'k': 'w1', 'l': 'Vitesse superficielle', 'u': 'm/s'},
            {'k': 'Re1', 'l': 'Nombre de Reynolds du lit', 'u': '-'},
            {'k': 'lambda_bed', 'l': 'Coefficient de frottement du lit', 'u': '-'},
            {'k': 'ksi_loc', 'l': 'Coefficient de perte de charge', 'u': '-'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        # Geometrie de conduite d'accueil (vitesse superficielle).
        self.d_hyd = 0.10  # m

        # Parametres lit poreux (Idelchik / Ergun).
        self.epsilon_prime = 0.40  # porosite (0..1)
        self.dgr = 0.010  # m, taille moyenne des grains
        self.phi1 = 1.0  # coeff. de forme des grains
        self.Bprime = 1.8  # 1.8 lisse ; 4.0 rugueux
        self.A_lam = 360.0  # constante visqueuse : 360 Idel'chik (8.8) ; 300 = Ergun 1952
        self.l0 = 0.50  # m, epaisseur du lit

        # Sorties
        self.rho = None
        self.mu = None
        self.nu = None
        self.A = None
        self.w1 = None
        self.Re1 = None
        self.del_char = None
        self.lambda_bed = None
        self.ksi_loc = None
        self.delta_P = None
        self.df = []

        self._wire_pressure_callbacks()

    @staticmethod
    def _check_positive(name, value):
        if value is None or value <= 0:
            raise ValueError(f"{name} doit etre > 0")

    def calculate(self):
        stamp(self)  # horodatage commun (results_frame)
        self._check_positive('d_hyd', self.d_hyd)
        self._check_positive('dgr', self.dgr)
        self._check_positive('phi1', self.phi1)
        self._check_positive('l0', self.l0)
        self._check_positive('Bprime', self.Bprime)
        self._check_positive('A_lam', self.A_lam)
        if self.epsilon_prime is None or self.epsilon_prime <= 0 or self.epsilon_prime >= 1:
            raise ValueError('epsilon_prime doit etre dans ]0,1[')

        fluid = self.Inlet.fluid
        P = self._pressure_ref()
        h = self.Inlet.h
        m = self.Inlet.F if self.Inlet.F is not None else 0.0

        self.rho = ThermoPropsSI('D', 'P', P, 'H', h, fluid)
        self.mu = ThermoPropsSI('V', 'P', P, 'H', h, fluid)
        self.nu = self.mu / self.rho if self.rho > 0 else None

        self.A = math.pi * self.d_hyd**2 / 4.0
        self.w1 = m / (self.rho * self.A) if self.A > 0 and self.rho > 0 else 0.0

        self.del_char = self.phi1 * self.dgr
        self.Re1 = self.w1 * self.del_char / self.nu if self.nu and self.nu > 0 else 0.0

        eps = self.epsilon_prime
        re_term = self.A_lam * (1.0 - eps) ** 2 / (eps**3 * max(self.Re1, 1e-12))
        quad_term = self.Bprime * (1.0 - eps) / (eps**3)
        self.lambda_bed = re_term + quad_term

        self.ksi_loc = self.lambda_bed * (self.l0 / self.del_char)
        self.delta_P = self.ksi_loc * 0.5 * self.rho * self.w1**2

        self.Outlet.fluid = fluid
        self.Outlet.h = h
        self.Outlet.F = m
        self._propagate_pressure(self.delta_P)

        self.df = pd.DataFrame(
            {'ErgunPackedBed': [self.Timestamp, fluid, m, self.d_hyd * 1000,
                                self.epsilon_prime, self.dgr * 1000, self.phi1, self.Bprime,
                                self.l0, self.w1, self.Re1, self.lambda_bed, self.ksi_loc,
                                self.delta_P, self.delta_P / 1000]},
            index=['Timestamp', 'fluid', 'F_kgs', 'd_hyd_mm',
                   'epsilon_prime', 'dgr_mm', 'phi1', 'Bprime',
                   'l0_m', 'w1_ms', 'Re1', 'lambda_bed', 'ksi_loc',
                   'dP_Pa', 'dP_kPa'])
        finalize_df(self)  # lignes communes P_in/P_out/F (results_frame)
