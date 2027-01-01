"""CoolingTower -- tour de refroidissement humide a contre-courant (methode de Merkel).

Reference : ASHRAE Handbook -- HVAC Systems and Equipment (2008), Chapitre 39
"Cooling Towers", section "Cooling Tower Theory". Modele de Merkel (1925),
integration de la demande par la quadrature de Chebyshev a 4 points (pratique
Cooling Technology Institute / ASHRAE).

Psychrometrie : REUTILISE la bibliotheque maison AHU.air_humide (pression de
vapeur saturante Hyland-Wexler, 2013 ASHRAE Fundamentals Ch.1) plutot qu'un
backend externe, pour rester coherent avec les composants AHU d'ESM.
    Cote air  : enthalpie kJ/kg air sec, humidite absolue g/kg, HR en fraction.
    Cote eau  : CoolProp (PropsSI) -- cp, chaleur latente, enthalpie.

Hypotheses de Merkel (Eq. 6-10 du chapitre) :
    - nombre de Lewis = 1 (transferts de masse et de chaleur sensible combines
      en un coefficient global base sur la difference d'enthalpie) ;
    - resistance de film negligee (coefficient global sur l'enthalpie h' de l'eau) ;
    - perte par evaporation negligee dans le bilan enthalpique : G dh = cp_eau L dt.

Caracteristique de tour (demande, "number of transfer units") :
    KaV/L = integrale[t_froid -> t_chaud] cp_eau dt / (h'(t) - h_air(t))
    h'(t)    = enthalpie de l'air SATURE a la temperature d'eau t (kJ/kg air sec)
    h_air(t) = h_air_entree + (L/G) cp_eau (t - t_froid)   (bilan de Merkel, kJ/kg)

Caracteristique disponible (rating) : KaV/L ~ (L/G)^n, n ~ -0.6 (Eq. 13).

Deux modes :
    - DEMANDE (dimensionnement) : To_degC (eau froide cible) impose -> KaV/L requis.
    - RATING (hors-conception) : tower_C impose -> resout To_degC par bissection.

Convention Python (patron ThermodynamicCycles) :
    Inlet  = eau chaude (port_a, F > 0, fluid = 'water')
    Outlet = eau froide (F = Inlet.F - evaporation)
    Air_Inlet / Air_Outlet = air humide (etat + debit d'air sec optionnels).

VALIDATION (test/ThermodynamicCycles/CoolingTower/test_jaber_webb_1989.py, 2026-12-01)
------------------------------------------------------------------------------------
Jaber & Webb, J. Heat Transfer 111 (1989) 837-843 (`jaber_webb_1989`), p. 842 :
* rating KmA/mw = 1,87, mw/ma = 1, 35 C, Twb 20 C : eau froide 25,05 C pour
  25 C publies (0,05 K) ;
* sizing 35 -> 30 C, Twb 25 C, mw/ma = 1 : KaV/L = 0,778 pour 0,76 (LMED) et
  0,74 (e-NTU un increment), que l'article dit sous-estimes ; Tchebychev a
  ~1 % de Simpson selon l'article ;
* enthalpie d'air sature (AHU.air_humide) 0,2 a 0,4 % sous les valeurs de
  l'article -- ecart documente.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from AHU.air_humide.air_humide import Air_h, Air_w, Air_T_wb
from CoolProp.CoolProp import PropsSI
import pandas as pd

# Points de la quadrature de Chebyshev a 4 points (fractions du range depuis
# l'eau froide) -- pratique CTI/ASHRAE pour l'integrale de Merkel.
_CHEBYSHEV_FRACTIONS = (0.1, 0.4, 0.6, 0.9)


def saturated_air_enthalpy(T_degC):
    """Enthalpie de l'air sature (HR=100%) a T, kJ/kg air sec (psychrometrie ESM)."""
    return Air_h(T_db=T_degC, w=Air_w(RH=100, T_db=T_degC))


def _T_from_saturated_enthalpy(h_kJ, lo=0.0, hi=95.0):
    """Temperature (degC) telle que l'air sature ait l'enthalpie h_kJ (bissection)."""
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if saturated_air_enthalpy(mid) < h_kJ:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def merkel_demand(t_hot_degC, t_cold_degC, h_air_in_kJ, LG, cp_w_kJ):
    """KaV/L requis (demande) par quadrature de Chebyshev 4 points.

    h_air_in_kJ : enthalpie de l'air entrant (kJ/kg air sec)
    cp_w_kJ     : chaleur massique de l'eau (kJ/kg-K)
    LG          : ratio L/G (kg eau / kg air sec)
    """
    R = t_hot_degC - t_cold_degC
    if R <= 0:
        return 0.0
    s = 0.0
    for f in _CHEBYSHEV_FRACTIONS:
        t = t_cold_degC + f * R
        h_air = h_air_in_kJ + LG * cp_w_kJ * (t - t_cold_degC)
        dh = saturated_air_enthalpy(t) - h_air
        if dh <= 0.0:
            # Potentiel d'enthalpie nul/negatif : approche inatteignable -> demande infinie.
            return float('inf')
        s += 1.0 / dh
    return cp_w_kJ * R * s / 4.0


class Object:
    INTERFACE = {
        'titre': 'Tour de refroidissement (Merkel)',
        'entrees': ['Inlet', 'Air_Inlet'], 'sorties': ['Outlet', 'Air_Outlet'],
        'parametres': [
            {'k': 'T_air_in_degC', 'l': "Température sèche de l'air entrant", 'u': '°C', 'defaut': 25.0},
            {'k': 'RH_in', 'l': "Humidité relative de l'air entrant (fraction)", 'u': '-', 'defaut': 0.5},
            {'k': 'wet_bulb_degC', 'l': 'Température humide (prioritaire si fournie)', 'u': '°C', 'defaut': None},
            {'k': 'LG', 'l': 'Rapport eau/air L/G', 'u': 'kg/kg air sec', 'defaut': 1.0},
            {'k': 'air_flow_dry_kgs', 'l': "Débit d'air sec", 'u': 'kg/s', 'defaut': None},
            {'k': 'To_degC', 'l': "Température d'eau froide visée", 'u': '°C', 'defaut': None},
            {'k': 'tower_C', 'l': 'Coefficient C de la caractéristique de tour', 'u': '-', 'defaut': 1.3},
            {'k': 'tower_n', 'l': 'Exposant n de la caractéristique de tour', 'u': '-', 'defaut': -0.6},
        ],
        'choix': [],
        'resultats': [
            {'k': 'KaV_L', 'l': 'Caractéristique KaV/L', 'u': '-'},
            {'k': 'range_K', 'l': 'Écart de température eau', 'u': 'K'},
            {'k': 'approach_K', 'l': 'Approche', 'u': 'K'},
            {'k': 'Q_flow', 'l': 'Puissance rejetée', 'u': 'W'},
            {'k': 'evaporation_kgs', 'l': "Débit d'eau évaporée", 'u': 'kg/s'},
            {'k': 'T_air_out_degC', 'l': "Température de l'air sortant", 'u': '°C'},
        ],
    }

    def __init__(self):
        self.Timestamp = None

        self.Inlet = FluidPort()    # eau chaude
        self.Outlet = FluidPort()   # eau froide

        # Ports air (patron flowsheet). Si un debit d'air sec Air_Inlet.F est
        # fourni, le ratio L/G en decoule ; sinon on retombe sur self.LG.
        self.Air_Inlet = FluidPort()
        self.Air_Outlet = FluidPort()

        # --- Air d'entree (repli scalaire si non porte par Air_Inlet) ---
        self.T_air_in_degC = 25.0   # bulbe sec (degC)
        self.RH_in = 0.5            # humidite relative (FRACTION 0..1)
        self.wet_bulb_degC = None   # bulbe humide (degC) ; si fourni, prioritaire

        # --- Ratio eau/air ---
        self.LG = 1.0               # L/G (kg eau / kg air sec), si pas de debit d'air
        self.air_flow_dry_kgs = None  # G (kg/s air sec) ; alternative a Air_Inlet.F

        # --- Mode DEMANDE : eau froide cible ---
        self.To_degC = None

        # --- Mode RATING : caracteristique de tour disponible ---
        self.tower_C = None         # KaV/L_dispo = tower_C*(L/G)^tower_n
        self.tower_n = -0.6         # exposant (ASHRAE : -0.55..-0.65)

        # --- Sorties ---
        self.KaV_L = None
        self.range_K = None
        self.approach_K = None
        self.wet_bulb_used_degC = None
        self.Q_flow = None          # W rejetes par l'eau (positif)
        self.evaporation_kgs = None
        self.T_air_out_degC = None
        self.w_air_in = None        # g/kg air sec
        self.w_air_out = None       # g/kg air sec (air sature)
        self.makeup_note = None
        self.df = []

    # -- helpers ------------------------------------------------------------
    def _resolve_air_inlet(self):
        """(T bulbe sec degC, HR fraction) : port Air_Inlet si porte, sinon scalaires."""
        t_db = self.T_air_in_degC
        rh = self.RH_in
        if self.Air_Inlet is not None and self.Air_Inlet.T is not None:
            t_db = self.Air_Inlet.T - 273.15
            rh = getattr(self.Air_Inlet, 'RH', None)
            if rh is None:
                rh = self.RH_in
        return t_db, max(1e-4, min(1.0, rh))

    def _resolve_air_state(self, t_db, rh):
        """Etat air entrant COHERENT (twb, h[kJ/kg], w[g/kg]) sur une seule reference.

        Utiliser la MEME reference pour h et w est indispensable au bilan de masse
        d'evaporation (sinon la chaleur latente peut depasser Q -- non physique).
        """
        rh_pct = rh * 100.0
        if self.wet_bulb_degC is not None:
            twb = self.wet_bulb_degC
            h_in = saturated_air_enthalpy(twb)                 # air ~ sature au bulbe humide
            w_in = Air_w(RH=100, T_db=twb)
        else:
            twb = Air_T_wb(T_db=t_db, RH=rh_pct)
            h_in = Air_h(T_db=t_db, w=Air_w(RH=rh_pct, T_db=t_db))
            w_in = Air_w(RH=rh_pct, T_db=t_db)
        return twb, h_in, w_in

    def _resolve_LG(self):
        """L/G effectif : derive du debit d'air sec connecte si dispo, sinon self.LG."""
        G = self.air_flow_dry_kgs
        if G is None and self.Air_Inlet is not None and self.Air_Inlet.F is not None:
            G = self.Air_Inlet.F
        if G is not None and G > 0 and self.Inlet.F is not None:
            return self.Inlet.F / G, G
        return self.LG, (self.Inlet.F / self.LG if self.Inlet.F is not None else None)

    # -- calcul -------------------------------------------------------------
    def calculate(self):
        P = self.Inlet.P if self.Inlet.P is not None else 101325.0
        t_hot = self.Inlet.T - 273.15 if self.Inlet.T is not None else None
        if t_hot is None:
            raise ValueError("CoolingTower: eau chaude (Inlet) non definie")

        t_db, rh = self._resolve_air_inlet()
        twb, h_air_in, self.w_air_in = self._resolve_air_state(t_db, rh)
        self.wet_bulb_used_degC = twb

        cp_w_J = PropsSI('C', 'T', self.Inlet.T, 'P', P, 'water')   # J/kg-K (eau)
        cp_w_kJ = cp_w_J / 1000.0                                   # kJ/kg-K (cote air)

        LG, G = self._resolve_LG()
        self.LG = LG

        if self.To_degC is not None:
            # --- MODE DEMANDE ---
            t_cold = self.To_degC
            self.KaV_L = merkel_demand(t_hot, t_cold, h_air_in, LG, cp_w_kJ)
        elif self.tower_C is not None:
            # --- MODE RATING : bissection sur t_cold ---
            available = self.tower_C * (LG ** self.tower_n)
            self.KaV_L = available
            lo, hi = twb + 1e-3, t_hot - 1e-3
            if hi <= lo:
                t_cold = t_hot
            else:
                for _ in range(80):
                    mid = 0.5 * (lo + hi)
                    d = merkel_demand(t_hot, mid, h_air_in, LG, cp_w_kJ)
                    if d > available:   # tour insuffisante a cette approche -> augmenter t_cold
                        lo = mid
                    else:
                        hi = mid
                t_cold = 0.5 * (lo + hi)
        else:
            raise ValueError("CoolingTower: definir To_degC (demande) ou tower_C (rating)")

        self.range_K = t_hot - t_cold
        self.approach_K = t_cold - twb

        # --- Cote air : sortie ~ saturee, enthalpie par bilan de Merkel ---
        h_air_out = h_air_in + LG * cp_w_kJ * self.range_K       # kJ/kg air sec
        self.T_air_out_degC = _T_from_saturated_enthalpy(h_air_out)
        self.w_air_out = Air_w(RH=100, T_db=self.T_air_out_degC)  # g/kg

        # --- Cote eau ---
        self.Outlet.fluid = self.Inlet.fluid
        self.Outlet.P = self.Inlet.P
        if self.Inlet.F is not None:
            self.Q_flow = self.Inlet.F * cp_w_J * self.range_K   # W
            if G is not None and G > 0:
                # bilan de masse : evaporation = G * variation d'humidite absolue (g/kg -> kg/kg)
                self.evaporation_kgs = G * (self.w_air_out - self.w_air_in) / 1000.0
            else:
                h_fg = PropsSI('H', 'T', t_cold + 273.15, 'Q', 1, 'water') - \
                    PropsSI('H', 'T', t_cold + 273.15, 'Q', 0, 'water')
                self.evaporation_kgs = self.Q_flow / h_fg if h_fg > 0 else None
            self.Outlet.F = self.Inlet.F - (self.evaporation_kgs or 0.0)
        else:
            self.Q_flow = None
            self.Outlet.F = self.Inlet.F

        self.Outlet.h = PropsSI('H', 'T', t_cold + 273.15, 'P', self.Outlet.P, 'water')

        # --- Peuplement du port Air_Outlet ---
        self.Air_Outlet.fluid = self.Air_Inlet.fluid if self.Air_Inlet is not None else 'humid_air'
        self.Air_Outlet.P = P
        self.Air_Outlet.T = self.T_air_out_degC + 273.15
        self.Air_Outlet.h = h_air_out            # kJ/kg air sec (convention air_humide)
        self.Air_Outlet.F = G                    # debit d'air sec (kg/s), None si inconnu
        self.Air_Outlet.RH = 1.0                 # sature
        self.Air_Outlet.w = self.w_air_out       # g/kg

        self.makeup_note = (
            "evaporation seule (dérive/purge non modélisées)"
            if self.evaporation_kgs is not None else None
        )

        self.df = pd.DataFrame(
            {'CoolingTower': [
                self.Timestamp,
                round(t_hot, 3),
                round(t_cold, 3),
                round(twb, 3),
                round(self.range_K, 3),
                round(self.approach_K, 3),
                round(self.KaV_L, 4) if self.KaV_L not in (None, float('inf')) else self.KaV_L,
                round(self.LG, 4),
                round(self.Q_flow / 1000.0, 3) if self.Q_flow is not None else None,
                round(self.evaporation_kgs * 3600.0, 4) if self.evaporation_kgs is not None else None,
                round(self.T_air_out_degC, 3),
                round(self.w_air_out, 3),
            ]},
            index=['Timestamp', 'T_eau_chaude_degC', 'T_eau_froide_degC',
                   'T_bulbe_humide_degC', 'Range_K', 'Approche_K', 'KaV_L',
                   'L_sur_G', 'Q_rejete_kW', 'Evaporation_kg_h',
                   'T_air_sortie_degC', 'w_air_sortie_g_kg'])
