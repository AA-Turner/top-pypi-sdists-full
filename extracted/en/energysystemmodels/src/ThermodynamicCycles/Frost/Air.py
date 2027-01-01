"""Air -- conditions amont air humide (Modelica Croissance_Du_Givre.Air).

Calcule les flux sensible et latent sur la surface du givre :
    Q_sens = h_a * A_T * (T_in - Ts)
    Q_lat  = h_m * A_T * Lsv * (w_in - w_s(Ts))
    Q_sens = m_a * Cp_a * (T_in - T_out)   (corrigé le 28/09/2026, voir calculate)

h_a est obtenu via correlation Nusselt plaque plane (ASHRAE).
h_m via analogie Lewis : h_m = h_a / (Le * Cp_a)

Humidité amont (corrigé le 28/09/2026) : ``HR_in`` n'était pas lu -- seul
``w_in`` (0,0039 kg/kg en dur, comme dans le Modelica) servait, et
``HR_in = 0.50`` affiché ne correspondait pas (3,9 g/kg à 13 °C font ~42 %).
Désormais :

* ``w_in`` seul (``HR_in = None``, défaut) : ``w_in`` est utilisé ;
* ``HR_in`` seul (``w_in = None``) : ``w_in = w(HR_in, T_in)`` ;
* aucun des deux : ``w_in = 0.0039`` (défaut du Modelica) ;
* les deux : ils doivent être cohérents (écart relatif <= ``rtol_humidite``),
  sinon ``ValueError``.

Les valeurs réellement employées sont publiées dans ``w_in_used`` et
``HR_in_used``.

VALIDATION (09/12/2026, VA82) -- statut PARTIEL :
* flux sensible (Nu plaque plane, h_a, Q_sens) : Cengel & Ghajar, *Heat and
  Mass Transfer* 5e ed. SI (2015), Example 7-1 p. 433-434 (``cengel_2015``,
  relu ; huile moteur, Re 4,024e4 laminaire) : Nu 1912,9 pour 1913, h 55,25
  W/(m2 K) pour 55,25, Q 11 049 W pour 11 050 ;
* pression de vapeur saturante ``Pvsat`` : ASHRAE Fundamentals 2021 ch. 1,
  Table 3 p. 1.6-1.7 (``ashrae_fundamentals_2021``, relue), -20 a 20 degC
  (glace sous 0 degC) : ecart <= 0,02 % ;
* flux LATENT (analogie de Lewis, Le = 1) : aucun exemple chiffre publie
  rejoue -- reste a valider.
Test : test/ThermodynamicCycles/test_frost_air_cengel_7_1_ashrae_table3.py.
"""

import pandas as pd

from ThermodynamicCycles.Frost.correlations import (
    Pvsat, Humid_absolue, Re, Pr, Nu_Plaque,
)
from ThermodynamicCycles.results_frame import with_timestamp


class Object:
    INTERFACE = {'titre': 'Air humide sur surface givrée (échanges)', 'entrees': [], 'sorties': [], 'parametres': [{'k': 'T_in', 'l': "Température d'entrée de l'air", 'u': 'K', 'defaut': 286.0}, {'k': 'm_a', 'l': "Débit d'air", 'u': 'kg/s', 'defaut': 0.22}, {'k': 'V', 'l': "Vitesse de l'air", 'u': 'm/s', 'defaut': 2.12}, {'k': 'L', 'l': 'Longueur de plaque', 'u': 'm', 'defaut': 0.506}, {'k': 'HR_in', 'l': 'Humidité relative en entrée (0-1)', 'u': '-', 'defaut': None}, {'k': 'w_in', 'l': 'Humidité absolue en entrée', 'u': 'kg/kg', 'defaut': None}, {'k': 'Ts', 'l': 'Température de surface du givre', 'u': 'K', 'defaut': 273.15}, {'k': 'A_T', 'l': "Surface d'échange", 'u': 'm²', 'defaut': 0.153824}], 'choix': [], 'resultats': [{'k': 'h_a', 'l': 'Coefficient de convection', 'u': 'W/(m²·K)'}, {'k': 'h_m', 'l': 'Coefficient de transfert de masse', 'u': 'kg/(m²·s)'}, {'k': 'Q_sens', 'l': 'Flux sensible', 'u': 'W'}, {'k': 'Q_lat', 'l': 'Flux latent', 'u': 'W'}, {'k': 'T_out', 'l': 'Température de sortie', 'u': 'K'}, {'k': 'Re', 'l': 'Nombre de Reynolds', 'u': '-'}, {'k': 'Nu', 'l': 'Nombre de Nusselt', 'u': '-'}]}

    def __init__(self):
        # Parametres physiques (defauts du Modelica)
        self.Timestamp = None
        self.T_in = 286.0            # K  -- 13 degC
        self.m_a = 0.22              # kg/s
        self.V = 2.12                # m/s
        self.L = 0.506               # m  -- longueur plaque
        self.HR_in = None            # humidite relative [0-1] (None : déduite de w_in)
        self.Cp_a = 1006.0           # J/kg/K
        self.rho_a = 1.198           # kg/m3
        self.Mu_a = 1.82e-5          # Pa.s
        self.k_a = 0.02581           # W/m/K
        self.Lsv = 2834.5e3          # J/kg
        self.Le = 1.0                # nombre de Lewis
        # w_in (kg/kg) ; None : déduit de HR_in, ou 0.0039 (défaut Modelica)
        # si HR_in est aussi None.
        self.w_in = None
        self.rtol_humidite = 1e-3    # tolérance NUMÉRIQUE de cohérence HR_in / w_in
        self.w_in_used = None
        self.HR_in_used = None

        # Inputs (depuis surface) -- mis a jour avant calculate()
        self.Ts = 273.15             # K -- temp surface du givre (du modele frost)
        self.A_T = 0.506 * 0.304     # m2 (vient de Fin)

        # Sorties
        self.h_a = None
        self.h_m = None
        self.w_s = None
        self.Q_sens = None
        self.Q_lat = None
        self.T_out = None
        self.Re = None
        self.Nu = None
        self.df = None

    W_IN_MODELICA = 0.0039           # kg/kg -- défaut du modèle Modelica porté

    def _humidite_amont(self):
        """(w_in, HR_in) réellement employés (voir la docstring du module)."""
        Pvs = Pvsat(self.T_in)
        if self.HR_in is not None:
            if not 0.0 <= self.HR_in <= 1.0:
                raise ValueError("Frost.Air : HR_in = %r hors de [0 ; 1] "
                                 "(fraction, pas pourcentage)." % (self.HR_in,))
            w_hr = Humid_absolue(self.HR_in * Pvs, 1.0)
            if self.w_in is None:
                return w_hr, self.HR_in
            if abs(self.w_in - w_hr) > self.rtol_humidite * w_hr:
                raise ValueError(
                    "Frost.Air : HR_in = %.3f et w_in = %.5f kg/kg sont "
                    "incohérents à T_in = %.2f °C (HR_in donne w_in = %.5f). "
                    "Fixer l'un des deux et laisser l'autre à None."
                    % (self.HR_in, self.w_in, self.T_in - 273.15, w_hr))
            return self.w_in, self.HR_in
        w = self.W_IN_MODELICA if self.w_in is None else self.w_in
        # HR correspondant : Pv = P w / (0.62198 + w), P = 101300 Pa
        # (même pression que Humid_absolue)
        HR = 101300.0 * w / (0.62198 + w) / Pvs
        return w, HR

    def calculate(self):
        self.w_in_used, self.HR_in_used = self._humidite_amont()
        # h_a via Nusselt plaque plane
        self.Re = Re(self.rho_a, self.V, self.L, self.Mu_a)
        self.Nu = Nu_Plaque(self.Re, Pr(self.Cp_a, self.Mu_a, self.k_a))
        self.h_a = self.k_a * self.Nu / self.L
        self.h_m = self.h_a / (self.Le * self.Cp_a)

        # Humidite saturante a la surface
        self.w_s = Humid_absolue(Pvsat(self.Ts), 1.0)

        # Flux
        self.Q_sens = self.h_a * self.A_T * (self.T_in - self.Ts)
        self.Q_lat = self.h_m * self.A_T * self.Lsv * (self.w_in_used - self.w_s)

        # Temperature sortie. Corrigé le 28/09/2026 : seule la chaleur
        # SENSIBLE refroidit l'air ; le latent part avec la vapeur déposée.
        self.T_out = self.T_in - self.Q_sens / (self.m_a * self.Cp_a)

        self.df = pd.DataFrame(
            {'Air': [self.T_in - 273.15, self.T_out - 273.15, self.Ts - 273.15,
                     self.HR_in_used, self.w_in_used, self.w_s,
                     self.h_a, self.h_m,
                     self.Q_sens, self.Q_lat, self.Re, self.Nu]},
            index=['Tin_degC', 'Tout_degC', 'Ts_degC',
                   'HR_in', 'w_in_kgkg', 'w_s_kgkg',
                   'h_a_W_m2K', 'h_m_kgs_m2',
                   'Q_sens_W', 'Q_lat_W', 'Re', 'Nu'])
        with_timestamp(self)
