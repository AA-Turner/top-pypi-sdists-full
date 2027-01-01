"""ReverseOsmosis -- dessalement par osmose inverse (RO).

Deux milieux (meme couple solvant-solute, concentrations differentes) separes par
une membrane semi-permeable. En appliquant au milieu concentre une pression
superieure a la pression osmotique pi, le solvant migre du concentre vers le dilue
(osmose inverse) : on recueille de l'autre cote un permeat de tres faible salinite.
L'energie consommee est UNIQUEMENT le travail de compression de la solution initiale
-- bien inferieur a la chaleur des procedes thermiques.

Reference : R. Gicquel, "Energy Systems", chap. 17, section "Reverse osmosis
desalination", Eq. 17.6 a 17.9.

    (17.6)  pi = i * X * R * T          pression osmotique (loi de van't Hoff) ;
                                        X = concentration molaire du solute, i =
                                        nombre d'ions par molecule dissociee.
    (17.7)  Je = A * (dP - dpi)         flux de solvant a travers la membrane ;
                                        A = permeabilite a l'eau de la membrane.
    (17.8)  A = A0 * exp(-E/R (1/298 - 1/T))   dependance en temperature (Arrhenius).
    (17.9)  Js = B * dX                 flux de solute (fuite de sel) ; B = permeabilite
                                        au sel (independante de la temperature).

Taux de conversion  = debit a travers la membrane / debit d'alimentation.
Taux de retention   = (X_alim - X_permeat) / X_alim.

Puissance de compression = dP * debit volumique d'alimentation (le concentrat sous
pression peut ensuite etre detendu dans une turbine pour recuperer une partie de
l'energie). Exemple du livre (membrane Dow FilmTech SW30-4040, eau de mer) : 63.3 kW
pour produire 1 kg/s d'eau douce, soit ~2x la compression mecanique de vapeur.

Ports de sortie (2026-12-01, item 16 de la loop) : renseignes SEULEMENT si
``Feed_Inlet.P`` est connu (sans pression d'alimentation, aucune pression de
sortie n'est deductible : P et h restent ``None``, comme avant). Le procede est
isotherme a ``T_degC``. HYPOTHESES DECLAREES :
  * concentrat a ``Feed_Inlet.P + dP`` : perte de charge le long de la membrane
    negligee (pas de correlation au modele) ;
  * permeat a ``P_permeate_Pa`` s'il est saisi, sinon a ``Feed_Inlet.P`` ;
  * enthalpie de l'eau pure a (T, P) : la salinite n'entre pas dans h.

Corrections du 23/12/2026 (VB67)
--------------------------------
* **Saumure.** Le sel non passe se concentre dans la saumure, dont la pression
  osmotique limite la conversion en SORTIE de membrane. ``salinity_brine_g_L`` =
  (Xf - r.Xp) / (1 - r) (bilan de sel, r = ``recovery``) et ``pi_brine_bar`` sont
  publies ; ``calculate`` refuse dP <= pi_saumure - pi_permeat (Seader 2011,
  p. 532 : « ΔP must be > Δπ for reverse osmosis to occur »). HYPOTHESE : meme
  masse volumique pour l'alimentation, le permeat et la saumure.
* **Js_flux en kg/(m2.s)** : 1 g/L = 1 kg/m3, donc Js = B (Xf - Xp) sans division.
  Avant cette date, la valeur publiee etait 1000 fois plus petite.
* **osmotic_method** choisit la loi de la pression osmotique (g/L, bar, a 25 °C
  et 35 g/L de NaCl ; Stoughton et Lietzke, cites par Seader p. 532 : 25,4 bar) :
    'van_t_hoff'  (defaut, inchange) : pi = i X R T, eq. 17.6      -> 29,7 bar
    'applegate'   pi[psia] = 1,12 T Sum(m), Seader eq. 14-92 p. 531 -> 27,6 bar
    'tds_lineaire' 75,84 kPa par 1000 ppm (g/L) de sels dissous, El-Dessouky et
                  Ettouney 2002 p. 415, sans effet de T ni de i     -> 26,5 bar
  Les trois surestiment pi du NaCl (+17 %, +9 %, +5 %) : cote prudent.

VALIDATION (test/Reference/test_vb63_vb67_corrections.py)
---------------------------------------------------------
* Seader, Henley & Roper 2011, Example 14.11 p. 533 (NaCl 1,8 / 0,05 % masse,
  1000 / 50 psia, 25 °C), 'applegate' : pi = 14,2 / 0,39 atm (publie 14,2 / 0,4),
  flux d'eau 5,59e-4 cm/s (publie 5,59e-4), flux de sel 4,87e-9 mol/(cm2.s)
  (publie 4,86e-9).
* El-Dessouky & Ettouney 2002, p. 430 (42 g/L, 2,5 kg/s -> 1 kg/s, 0,145 g/L),
  'tds_lineaire' : saumure 69,903 g/L, pi = 3185,28 / 5301,45 / 11,00 kPa, publies
  a l'identique.
* Gicquel 2021, p. 486 : compression 63,3 kW pour 1 kg/s.

LIMITES : Je_flux et Js_flux sont ceux de l'ENTREE de membrane (concentration de
l'alimentation), sans polarisation de concentration (Seader eq. 14-96) ni perte de
charge. Seader annonce 385 psia pour 35 g/L avec son eq. 14-92, qui rend 400 psia.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from math import exp

from CoolProp.CoolProp import PropsSI
import pandas as pd
from ThermodynamicCycles.recalcul import oublier, publier

_R = 8.314          # J/mol-K
_M_NaCl = 58.44e-3  # kg/mol
_PSI = 6894.757293168  # Pa (definition exacte du psi)
#: Seader 2011, eq. 14-92 p. 531 : pi [psia] = 1,12 T [K] Sum(m) [mol/L].
_C_APPLEGATE = 1.12
#: El-Dessouky & Ettouney 2002, p. 415 : 75,84 kPa par 1000 ppm (= 1 g/L, p. 430).
_C_TDS = 75.84e3

OSMOTIC_METHODS = ('van_t_hoff', 'applegate', 'tds_lineaire')


def references():
    from ThermodynamicCycles.References import cite
    return [cite('gicquel_2021', chapter='17', page='483-486', note='eq. 17.6 a 17.9'),
            cite('seader_2011', chapter='14', page='531-533',
                 note='eq. 14-92 (Applegate), Example 14.11'),
            cite('el_dessouky_2002', chapter='7', page='415, 430',
                 note='75,84 kPa par 1000 ppm ; bilan de sel de la saumure')]


def osmotic_pressure(salinity_g_L, T_degC=25.0, i=2, M_solute=_M_NaCl,
                     method='van_t_hoff'):
    """Pression osmotique pi (Pa) ; par defaut loi de van't Hoff (Eq 17.6).

    salinity_g_L : salinite (g/L) ; i : coefficient de van't Hoff (2 pour NaCl) ;
    method : une des ``OSMOTIC_METHODS`` (voir l'en-tete du module). 'tds_lineaire'
    ne depend ni de T, ni de i, ni de M_solute.
    """
    if method not in OSMOTIC_METHODS:
        raise ValueError("ReverseOsmosis: osmotic_method = %r inconnue ; attendu %s"
                         % (method, ', '.join(OSMOTIC_METHODS)))
    if method == 'tds_lineaire':
        return _C_TDS * salinity_g_L
    if method == 'applegate':
        molarite = salinity_g_L / (M_solute * 1000.0)     # mol/L
        return _C_APPLEGATE * (T_degC + 273.15) * i * molarite * _PSI
    X = (salinity_g_L / 1000.0) / M_solute * 1000.0   # mol/m3
    return i * X * _R * (T_degC + 273.15)


class Object:
    INTERFACE = {
        'titre': 'Dessalement par osmose inverse',
        'entrees': ['Feed_Inlet'], 'sorties': ['Permeate_Outlet', 'Brine_Outlet'],
        'parametres': [
            {'k': 'mdot_permeate', 'l': "Débit d'eau douce produite", 'u': 'kg/s', 'defaut': 1.0},
            {'k': 'mdot_feed', 'l': "Débit d'alimentation", 'u': 'kg/s', 'defaut': None},
            {'k': 'recovery', 'l': 'Taux de conversion', 'u': '-', 'defaut': 0.1},
            {'k': 'salinity_feed_g_L', 'l': "Salinité de l'alimentation", 'u': 'g/L', 'defaut': 35.0},
            {'k': 'salinity_permeate_g_L', 'l': 'Salinité du perméat', 'u': 'g/L', 'defaut': 0.5},
            {'k': 'T_degC', 'l': 'Température', 'u': '°C', 'defaut': 25.0},
            {'k': 'dP_bar', 'l': 'Pression appliquée', 'u': 'bar', 'defaut': 65.0},
            {'k': 'eta_pump', 'l': 'Rendement de la pompe HP', 'u': '-', 'defaut': 1.0},
        ],
        'choix': [
            {'k': 'osmotic_method', 'l': 'Loi de la pression osmotique',
             'options': ['van_t_hoff', 'applegate', 'tds_lineaire'],
             'defaut': 'van_t_hoff'},
        ],
        'resultats': [
            {'k': 'W_comp_kW', 'l': 'Puissance de pompage', 'u': 'kW'},
            {'k': 'W_specific_kWh_per_m3', 'l': 'Consommation spécifique', 'u': 'kWh/m3'},
            {'k': 'mdot_brine', 'l': 'Débit de saumure', 'u': 'kg/s'},
            {'k': 'pi_feed_bar', 'l': "Pression osmotique de l'alimentation", 'u': 'bar'},
            {'k': 'dpi_bar', 'l': 'Différence de pression osmotique', 'u': 'bar'},
            {'k': 'salinity_brine_g_L', 'l': 'Salinité de la saumure', 'u': 'g/L'},
            {'k': 'pi_brine_bar', 'l': 'Pression osmotique de la saumure', 'u': 'bar'},
            {'k': 'retention', 'l': 'Taux de rétention du sel', 'u': '-'},
        ],
    }

    def __init__(self):
        self.Timestamp = None

        # --- Ports (eau salee -> permeat) ---
        self.Feed_Inlet = FluidPort(fluid='water')
        self.Permeate_Outlet = FluidPort(fluid='water')
        self.Brine_Outlet = FluidPort(fluid='water')

        # --- Entrees ---
        self.mdot_permeate = 1.0     # kg/s d'eau douce produite (ou definir mdot_feed+recovery)
        self.mdot_feed = None        # kg/s (si defini, prioritaire avec recovery)
        self.recovery = 0.10         # taux de conversion (permeat / alimentation)
        self.salinity_feed_g_L = 35.0
        self.salinity_permeate_g_L = 0.5
        self.T_degC = 25.0
        self.i_vant_hoff = 2         # NaCl -> 2 ions
        self.osmotic_method = 'van_t_hoff'   # voir OSMOTIC_METHODS
        self.dP_bar = 65.0           # pression appliquee (doit depasser pi)
        self.eta_pump = 1.0          # rendement de la pompe HP
        self.rho = 1025.0            # masse volumique de l'eau de mer (kg/m3)
        # membrane (pour flux, optionnel)
        self.A_perm = None           # permeabilite a l'eau (m/s/Pa)
        self.B_perm = None           # permeabilite au sel (m/s)
        self.A0 = None               # pre-exponentiel Arrhenius
        self.E_arr = None            # energie d'activation (J/mol)
        self.P_permeate_Pa = None    # pression du permeat ; None -> Feed_Inlet.P

        # --- Sorties ---
        self._vider_resultats()

    def _vider_resultats(self):
        """Aucun resultat perime : un calcul refuse ne laisse que des None."""
        self.pi_feed_bar = None
        self.pi_permeate_bar = None
        self.dpi_bar = None          # pi alimentation - pi permeat
        self.salinity_brine_g_L = None   # bilan de sel
        self.pi_brine_bar = None
        self.mdot_brine = None
        self.W_comp_kW = None
        self.W_specific_kWh_per_m3 = None
        self.retention = None
        self.Je_flux = None          # flux de solvant (17.7), m/s, si A fourni
        self.Js_flux = None          # flux de solute (17.9), kg/(m2.s), si B fourni
        self.df = []

    def A_of_T(self):
        """Permeabilite a l'eau corrigee en temperature (Arrhenius, Eq 17.8)."""
        if self.A0 is None or self.E_arr is None:
            return self.A_perm
        T = self.T_degC + 273.15
        # A croit avec T (viscosite decroissante) : forme Arrhenius (Eq 17.8)
        return self.A0 * exp(-self.E_arr / _R * (1.0 / T - 1.0 / 298.15))

    def _refuser(self, message):
        """Refus explicite ; les ports de sortie ne gardent pas l'etat d'avant."""
        for port in (self.Permeate_Outlet, self.Brine_Outlet):
            port._F, port._P, port.h = None, None, None
        raise ValueError(message)

    def calculate(self):
        oublier(self)           # debit deduit au tour precedent (VB61)
        self._vider_resultats()
        if not (0 < self.recovery < 1):
            self._refuser("ReverseOsmosis: 0 < recovery < 1")

        # --- Pressions osmotiques (Eq 17.6 par defaut) et refus, AVANT toute
        #     publication : un refus ne laisse aucun resultat ---
        def pi(salinite):
            return osmotic_pressure(salinite, self.T_degC, self.i_vant_hoff,
                                    method=self.osmotic_method)
        pi_f, pi_p = pi(self.salinity_feed_g_L), pi(self.salinity_permeate_g_L)
        dP = self.dP_bar * 1e5
        if self.dP_bar <= pi_f / 1e5:
            self._refuser(
                f"ReverseOsmosis: dP ({self.dP_bar} bar) doit depasser pi ({pi_f / 1e5:.1f} bar) "
                "pour inverser l'osmose")
        # bilan de sel : Mf.Xf = Mp.Xp + Mb.Xb (El-Dessouky 2002, p. 430)
        r = self.recovery
        X_b = (self.salinity_feed_g_L - r * self.salinity_permeate_g_L) / (1.0 - r)
        if X_b < 0:
            self._refuser(
                f"ReverseOsmosis: le permeat ({self.salinity_permeate_g_L} g/L) emporte plus de sel "
                f"que l'alimentation ({self.salinity_feed_g_L} g/L) n'en apporte")
        pi_b = pi(X_b)
        if dP <= pi_b - pi_p:
            self._refuser(
                f"ReverseOsmosis: dP ({self.dP_bar} bar) ne depasse pas l'ecart de pression osmotique "
                f"en sortie ({(pi_b - pi_p) / 1e5:.2f} bar) : a la conversion {r:g}, la saumure atteint "
                f"{X_b:.1f} g/L. Baisser recovery ou augmenter dP_bar.")

        # --- Debits (bilan) ---
        if self.mdot_feed is not None:
            publier(self, 'mdot_permeate', self.mdot_feed * self.recovery)
        else:
            publier(self, 'mdot_feed', self.mdot_permeate / self.recovery)
        self.mdot_brine = self.mdot_feed - self.mdot_permeate

        self.pi_feed_bar = pi_f / 1e5
        self.pi_permeate_bar = pi_p / 1e5
        self.dpi_bar = (pi_f - pi_p) / 1e5
        self.salinity_brine_g_L = X_b
        self.pi_brine_bar = pi_b / 1e5

        # --- Flux membranaires (17.7)/(17.9) si permeabilites fournies ---
        A = self.A_of_T()
        if A is not None:
            self.Je_flux = A * (dP - (pi_f - pi_p))
        if self.B_perm is not None:
            dX = self.salinity_feed_g_L - self.salinity_permeate_g_L   # g/L = kg/m3
            self.Js_flux = self.B_perm * dX

        # --- Taux de retention ---
        self.retention = (self.salinity_feed_g_L - self.salinity_permeate_g_L) / self.salinity_feed_g_L

        # --- Puissance de compression = dP * debit volumique d'alimentation ---
        V_feed = self.mdot_feed / self.rho    # m3/s
        self.W_comp_kW = dP * V_feed / self.eta_pump / 1000.0
        V_perm = self.mdot_permeate / 1000.0  # m3/s d'eau douce (~1000 kg/m3)
        self.W_specific_kWh_per_m3 = self.W_comp_kW / (V_perm * 3600.0)

        # --- Ports ---
        self.Feed_Inlet.F = self.mdot_feed
        self.Permeate_Outlet.F = self.mdot_permeate
        self.Brine_Outlet.F = self.mdot_brine
        if self.Feed_Inlet.P is not None:
            T_K = self.T_degC + 273.15
            P_perm = (self.P_permeate_Pa if self.P_permeate_Pa is not None
                      else self.Feed_Inlet.P)
            for port, P in ((self.Permeate_Outlet, P_perm),
                            (self.Brine_Outlet, self.Feed_Inlet.P + dP)):
                port.fluid = 'water'
                port.P = P
                port.h = PropsSI('H', 'T', T_K, 'P', P, 'water')

        self.df = pd.DataFrame(
            {'ReverseOsmosis': [
                self.Timestamp,
                round(self.mdot_feed, 4),
                round(self.mdot_permeate, 4),
                round(self.recovery, 4),
                round(self.pi_feed_bar, 2),
                round(self.dP_bar, 2),
                round(self.retention, 4),
                round(self.W_comp_kW, 2),
                round(self.W_specific_kWh_per_m3, 2),
            ]},
            index=['Timestamp', 'feed_kg_s', 'permeate_kg_s', 'recovery', 'pi_feed_bar',
                   'dP_bar', 'retention', 'W_comp_kW', 'W_kWh_per_m3'])
