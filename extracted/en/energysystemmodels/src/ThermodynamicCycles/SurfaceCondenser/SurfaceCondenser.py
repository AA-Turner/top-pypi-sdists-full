"""SurfaceCondenser -- condenseur de surface (vapeur d'echappement d'une turbine a condensation).

Trois classes distinctes (separation design / consigne / comportement) :

* ``Object`` (CONSIGNE) : pression de condensation imposee -> puissance,
  condensat (sous-refroidissement en parametre), debit d'eau de refroidissement
  (si sa temperature de sortie est imposee) ou temperature de sortie d'eau (si
  son debit est donne) ;
* ``SurfaceCondenserBehavior`` (COMPORTEMENT) : materiel donne (UA, ou U x A,
  ou forme HEI de U) + eau de refroidissement + vapeur -> pression de
  condensation resultante ;
* ``SurfaceCondenserDesign`` (DESIGN) : consigne + U + geometrie de tube ->
  surface, nombre de tubes par passe, longueur.

Composition (aucune equation reecrite) :
    cote vapeur : ``Condenser.Object`` existant (condenseur de cycle, a la
        pression de son entree : saturation, sous-refroidissement, Q_cond) ;
    cote eau    : ``SingleStreamBalanceSetpointHEX`` existant (Qth impose ->
        sortie, ou Qth + To imposes -> debit deduit) ;
    comportement : efficacite ``effectiveness(NTU, C*=0, 'counterflow')`` du
        module ``TwoStreamSteadyHEX`` (Shah & Sekulic 2003, Table 3.3 p. 128 ;
        a C* = 0 : 1 - exp(-NTU)), soit l'equation (30.33) de Rao (2011) :
        Q = W_t C_t (T_c - t_i) [1 - exp(-UA / W_t C_t)].

Pourquoi pas ``TwoStreamSteadyHEX`` directement : son mode NUT prend le cp a
l'entree, indefini pour une vapeur humide (piege ``HEX`` de CLAUDE.md) ; son
mode segmente suivrait la condensation mais sous-refroidirait le condensat
jusqu'a l'eau froide (contre-courant integral), ce qu'un condenseur a puits
chaud ne fait pas. ``CondensationCalandreDesign`` calcule un h de condensation
par correlation (Shah, Cavallini) sur une geometrie de Kern : il reste le bon
outil pour un condenseur de procede, pas pour la regle HEI qui ignore le cote
vapeur (Rao 2011, p. 30-13).

Ports : ``Inlet`` (vapeur d'echappement, titre < 1 ou surchauffee),
``Outlet`` (condensat), ``Water_Inlet`` / ``Water_Outlet`` (eau de
refroidissement).

VALIDATION (test/ThermodynamicCycles/SurfaceCondenser/test_surface_condenser.py, 22/12/2026)
-----------------------------------------------------------------------------------------
Cengel & Ghajar, *Heat and Mass Transfer*, 5e ed. SI (2015), Example 11-3
p. 667-668 (relue) : vapeur condensant a 30 degC, eau de lac 14 -> 22 degC,
A = 45 m2, U = 2 100 W/(m2 K) ; DTLM 11,5 K, Q = 1 087 kW, eau 32,5 kg/s,
vapeur condensee 0,45 kg/s (hfg 2 431 kJ/kg).
* consigne (vapeur saturee 0,45 kg/s a P_sat(30 degC), sortie d'eau 22 degC) :
  Q 1 093,4 kW (+0,6 % : 0,45 kg/s est arrondi au centieme dans le livre ;
  hfg CoolProp 2 429,8 kJ/kg pour 2 431), eau 32,66 kg/s (+0,5 %), DTLM
  11,542 K (11,5 publie, arrondi) ;
* comportement (UA = 94 500 W/K, eau 32,5 kg/s a 14 degC, vapeur 1 087 kW /
  hfg) : T_sat 29,954 degC (-0,046 K), sortie d'eau 21,992 degC (-0,008 K),
  ecart venu des arrondis du livre (32,5 kg/s ; cp 4 184) ;
* design (meme consigne, U = 2 100) : A = 45,11 m2 pour 45 (+0,25 %).
Rao (ed.), *Energy and Power Generation Handbook* (ASME 2011), ch. 30
(K. P. Singh), eq. (30.21)-(30.23) p. 30-9 et (30.33) p. 30-11 (relues) :
forme HEI U = F1 F2 F3 C* u^0,5 (les constantes C* et les facteurs F1-F3 de
la norme HEI ne sont PAS dans la bibliotheque : ils sont des donnees de
l'utilisateur, aucune valeur par defaut n'en est tiree) ; exemple numerique
p. 30-11 : U = 500 Btu/(h ft2 F), A = 50 000 ft2, W = 10e6 lb/h, C = 1 ->
NTU = 2,5 et r = e^2,5 = 12,18 ; classe : NTU 2,502 (+0,08 %), r 12,21
(+0,2 %) -- cp CoolProp de l'eau a 20 degC, 4 183 J/(kg K), contre 1 Btu/(lb F).
Methode 'HEI' : coherence seulement (U = C_HEI sqrt(V) F_w F_m F_c rend le
meme etat que U impose), faute de la norme pour un cas publie.
Ecart declare (meme source p. 30-10) : la formule HEI s'ecarte des mesures
de terrain jusqu'a ~100 % (Wenzel) ; elle n'est qu'une regle de conception.
"""

import math

from scipy.optimize import brentq

from ThermodynamicCycles.Condenser import Condenser
from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI
from ThermodynamicCycles.HEX.SingleStreamBalanceSetpointHEX import Object as _WaterSideHEX
from ThermodynamicCycles.HEX.TwoStreamSteadyHEX import effectiveness
from ThermodynamicCycles.recalcul import oublier, publier
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

METHODS = ('UA', 'U_A', 'HEI')


def _lmtd_condensing(T_sat, T_in, T_out):
    """DTLM d'un condenseur (cote vapeur a T_sat constante), Rao (2011) eq. 30.22.

    None si les temperatures se croisent (sortie d'eau >= T_sat)."""
    d1, d2 = T_sat - T_in, T_sat - T_out
    if d1 <= 0 or d2 <= 0:
        return None          # croisement : aucun echangeur ne tient cette consigne
    if abs(d1 - d2) < 1e-12 * d1:
        return d1
    return (d1 - d2) / math.log(d1 / d2)


class Object:
    """Condenseur de surface -- CONSIGNE (pression de condensation imposee).

    VALIDATION : Cengel & Ghajar (2015) Example 11-3 p. 667-668 (voir la
    docstring du module) : Q +0,6 %, debit d'eau +0,5 %, DTLM 11,54 K pour 11,5.
    """

    INTERFACE = {
        'titre': 'Condenseur de surface (pression de condensation imposée)',
        'entrees': ['Inlet', 'Water_Inlet'],
        'sorties': ['Outlet', 'Water_Outlet'],
        'exemple_entrees': [
            {'fluide': 'water', 'debit_kg_s': 10.0, 't_c': 45, 'p_bar': 0.08},
            {'fluide': 'water', 'debit_kg_s': 600.0, 't_c': 20, 'p_bar': 2.5},
        ],
        'parametres': [
            {'k': 'P_cond_bar', 'l': "Pression de condensation (None = pression d'entrée)", 'u': 'bar', 'defaut': 0.08},
            {'k': 'subcooling', 'l': 'Sous-refroidissement du condensat', 'u': 'K', 'defaut': 0.0},
            {'k': 'T_water_out_degC', 'l': "Température de sortie d'eau (None = débit d'eau donné)", 'u': '°C', 'defaut': None},
            {'k': 'dp_water', 'l': "Perte de charge côté eau", 'u': 'Pa', 'defaut': 0.0},
        ],
        'choix': [],
        'resultats': [
            {'k': 'Q_cond_W', 'l': 'Puissance de condensation', 'u': 'W'},
            {'k': 'T_sat_degC', 'l': 'Température de condensation', 'u': '°C'},
            {'k': 'F_water', 'l': "Débit d'eau de refroidissement", 'u': 'kg/s'},
            {'k': 'T_water_out_C', 'l': "Température de sortie d'eau", 'u': '°C'},
            {'k': 'DTLM', 'l': 'Écart logarithmique moyen (vapeur à T_sat)', 'u': 'K'},
            {'k': 'TTD', 'l': 'Écart terminal (T_sat - sortie d’eau)', 'u': 'K'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.COND = Condenser.Object()          # cote vapeur (existant)
        self.WATER = _WaterSideHEX()      # cote eau (existant)
        self.Inlet = self.COND.Inlet
        self.Outlet = self.COND.Outlet
        self.Water_Inlet = self.WATER.Inlet
        self.Water_Outlet = self.WATER.Outlet

        self.P_cond_bar = None
        self.subcooling = 0.0
        self.T_water_out_degC = None
        self.dp_water = 0.0

        self.Q_cond_W = None
        self.T_sat_degC = None
        self.F_water = None
        self.T_water_out_C = None
        self.DTLM = None
        self.TTD = None
        self.temperature_cross = None
        self.df = None

    @vider_si_refus
    def calculate(self):
        oublier(self)
        port = self.Inlet
        if port.h is None or port.F is None or port.fluid is None:
            raise ValueError("SurfaceCondenser : Inlet (vapeur) sans etat complet (fluid, h, F)")
        if self.P_cond_bar is not None:
            if self.P_cond_bar <= 0:
                raise ValueError("SurfaceCondenser : P_cond_bar > 0 (recu %r)" % (self.P_cond_bar,))
            # arrivee isenthalpe a la pression du condenseur ; P d'entree = resultat publie
            publier(self, 'P', self.P_cond_bar * 1e5, cible=port)
        if port.P is None:
            raise ValueError("SurfaceCondenser : donner P_cond_bar ou la pression de Inlet")
        if self.subcooling < 0:
            raise ValueError("SurfaceCondenser : subcooling >= 0 (recu %r)" % (self.subcooling,))
        self.COND.subcooling = self.subcooling
        self.COND.Timestamp = self.Timestamp
        self.COND.calculate()
        Q = self.COND.Q_cond
        T_sat = self.COND.Tl_sat

        w = self.Water_Inlet
        if w.h is None or w.P is None or w.fluid is None:
            raise ValueError("SurfaceCondenser : Water_Inlet sans etat (fluid, P, h)")
        self.WATER.P_drop = self.dp_water
        self.WATER.Timestamp = self.Timestamp
        self.WATER.Qth = Q
        if self.T_water_out_degC is not None:
            saisie = w.F
            self.WATER.To = self.T_water_out_degC
            self.WATER.calculate()                 # debit d'eau deduit (Qth + To)
            F_calc = w.F
            w.F = saisie
            publier(self, 'F', F_calc, cible=w)
            self.WATER.Outlet.F = F_calc
        else:
            if w.F is None or w.F <= 0:
                raise ValueError("SurfaceCondenser : debit d'eau (Water_Inlet.F) ou "
                                 "T_water_out_degC a donner")
            self.WATER.To = None
            self.WATER.calculate()
        T_wi = ThermoPropsSI('T', 'P', w.P, 'H', w.h, w.fluid)
        T_wo = ThermoPropsSI('T', 'P', self.Water_Outlet.P, 'H', self.Water_Outlet.h, w.fluid)

        self.Q_cond_W = Q
        self.T_sat_degC = T_sat - 273.15
        self.F_water = w.F
        self.T_water_out_C = T_wo - 273.15
        self.TTD = T_sat - T_wo
        dtlm = _lmtd_condensing(T_sat, T_wi, T_wo)
        self.DTLM = dtlm
        # consigne irrealisable par un echangeur (sortie d'eau >= T_sat) : DTLM = None,
        # signale ici et refuse par le dimensionnement
        self.temperature_cross = dtlm is None
        self.df = build_df(self, {
            'P_cond_bar': round(port.P / 1e5, 6),
            'T_sat_degC': round(self.T_sat_degC, 3),
            'F_steam_kgs': round(port.F, 5),
            'Q_cond_kW': round(Q / 1e3, 3),
            'F_water_kgs': round(self.F_water, 4),
            'T_water_in_degC': round(T_wi - 273.15, 3),
            'T_water_out_degC': round(self.T_water_out_C, 3),
            'DTLM_K': None if dtlm is None else round(dtlm, 4),
            'TTD_K': round(self.TTD, 4),
        }, name='SurfaceCondenser')
        return self


class SurfaceCondenserBehavior:
    """Condenseur de surface -- COMPORTEMENT (materiel donne -> pression).

    Conductance : ``method='UA'`` (UA impose), ``'U_A'`` (U x A) ou ``'HEI'``
    (U = C_HEI sqrt(V_water) F_w F_m F_c, Rao 2011 eq. 30.23 ; C_HEI et facteurs
    fournis par l'utilisateur depuis la norme HEI). La pression est celle ou la
    chaleur cedee par la vapeur (``Object`` a cette pression) egale
    eps C_eau (T_sat - t_i), eps = 1 - exp(-UA / C_eau) (Rao eq. 30.33). Racine
    par Brent sur T_sat, residu publie (``residual_W``). Approximations
    declarees : enthalpie d'entree de vapeur fixe (pas de couplage avec la ligne
    de detente de la turbine), cp d'eau pris a l'entree, sous-refroidissement
    compte dans Q mais pas dans l'efficacite.

    VALIDATION : Cengel & Ghajar (2015) Example 11-3 p. 667-668 inverse :
    T_sat 29,954 degC pour 30 (-0,046 K) ; Rao (2011) p. 30-11 : NTU 2,502
    pour 2,5 (voir la docstring du module).
    """

    INTERFACE = {
        'titre': 'Condenseur de surface (UA ou HEI → pression de condensation)',
        'entrees': ['Inlet', 'Water_Inlet'],
        'sorties': ['Outlet', 'Water_Outlet'],
        'exemple_entrees': [
            {'fluide': 'water', 'debit_kg_s': 10.0, 't_c': 45, 'p_bar': 0.08},
            {'fluide': 'water', 'debit_kg_s': 600.0, 't_c': 20, 'p_bar': 2.5},
        ],
        'parametres': [
            {'k': 'UA', 'l': 'Conductance globale (méthode UA)', 'u': 'W/K', 'defaut': 3.0e6},
            {'k': 'U', 'l': "Coefficient d'échange global (méthode U_A)", 'u': 'W/(m2.K)', 'defaut': None},
            {'k': 'A', 'l': "Surface d'échange (méthodes U_A et HEI)", 'u': 'm2', 'defaut': None},
            {'k': 'C_HEI', 'l': 'Constante HEI du diamètre de tube (SI)', 'u': 'W/(m2.K)/(m/s)^0.5', 'defaut': None},
            {'k': 'V_water', 'l': "Vitesse de l'eau dans les tubes (HEI)", 'u': 'm/s', 'defaut': None},
            {'k': 'F_w', 'l': "Facteur HEI de température d'entrée d'eau", 'u': '-', 'defaut': 1.0},
            {'k': 'F_m', 'l': 'Facteur HEI de matériau et épaisseur de tube', 'u': '-', 'defaut': 1.0},
            {'k': 'F_c', 'l': 'Facteur de propreté', 'u': '-', 'defaut': 1.0},
            {'k': 'subcooling', 'l': 'Sous-refroidissement du condensat', 'u': 'K', 'defaut': 0.0},
            {'k': 'dp_water', 'l': 'Perte de charge côté eau', 'u': 'Pa', 'defaut': 0.0},
        ],
        'choix': [
            {'k': 'method', 'l': 'Conductance', 'options': ['UA', 'U_A', 'HEI'], 'defaut': 'UA'},
        ],
        'resultats': [
            {'k': 'P_cond_bar', 'l': 'Pression de condensation', 'u': 'bar'},
            {'k': 'T_sat_degC', 'l': 'Température de condensation', 'u': '°C'},
            {'k': 'Q_cond_W', 'l': 'Puissance de condensation', 'u': 'W'},
            {'k': 'T_water_out_C', 'l': "Température de sortie d'eau", 'u': '°C'},
            {'k': 'UA_used', 'l': 'Conductance retenue', 'u': 'W/K'},
            {'k': 'NTU', 'l': "Nombre d'unités de transfert (côté eau)", 'u': '-'},
            {'k': 'residual_W', 'l': 'Résidu du bilan vapeur / eau', 'u': 'W'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.SP = Object()                     # consigne reutilisee a chaque essai
        self.Inlet = self.SP.Inlet
        self.Outlet = self.SP.Outlet
        self.Water_Inlet = self.SP.Water_Inlet
        self.Water_Outlet = self.SP.Water_Outlet

        self.method = 'UA'
        self.UA = None
        self.U = None
        self.A = None
        self.C_HEI = None
        self.V_water = None
        self.F_w = 1.0
        self.F_m = 1.0
        self.F_c = 1.0
        self.subcooling = 0.0
        self.dp_water = 0.0

        self.P_cond_bar = None
        self.T_sat_degC = None
        self.Q_cond_W = None
        self.T_water_out_C = None
        self.UA_used = None
        self.NTU = None
        self.residual_W = None
        self.df = None

    def conductance(self):
        """UA retenu selon ``method`` (W/K)."""
        if self.method not in METHODS:
            raise ValueError("SurfaceCondenserBehavior : method %r inconnue (%s)"
                             % (self.method, ', '.join(METHODS)))
        if self.method == 'UA':
            if self.UA is None or self.UA <= 0:
                raise ValueError("SurfaceCondenserBehavior : UA > 0 requis (methode 'UA')")
            return float(self.UA)
        if self.A is None or self.A <= 0:
            raise ValueError("SurfaceCondenserBehavior : A > 0 requis (methode %r)" % self.method)
        if self.method == 'U_A':
            if self.U is None or self.U <= 0:
                raise ValueError("SurfaceCondenserBehavior : U > 0 requis (methode 'U_A')")
            return self.U * self.A
        if self.C_HEI is None or self.V_water is None or self.V_water <= 0:
            raise ValueError(
                "SurfaceCondenserBehavior : la methode 'HEI' demande C_HEI et V_water ; "
                "les constantes de la norme HEI ne sont pas fournies par la librairie "
                "(norme non detenue) -- les saisir depuis la norme.")
        return self.C_HEI * math.sqrt(self.V_water) * self.F_w * self.F_m * self.F_c * self.A

    def _run(self, T_sat, fluid):
        sp = self.SP
        sp.P_cond_bar = ThermoPropsSI('P', 'T', T_sat, 'Q', 0, fluid) / 1e5
        sp.subcooling = self.subcooling
        sp.T_water_out_degC = None
        sp.dp_water = self.dp_water
        sp.Timestamp = self.Timestamp
        sp.calculate()
        return sp

    @vider_si_refus
    def calculate(self):
        UA = self.conductance()
        w, s = self.Water_Inlet, self.Inlet
        if w.F is None or w.F <= 0 or w.h is None or w.P is None:
            raise ValueError("SurfaceCondenserBehavior : Water_Inlet doit porter F, P, h")
        if s.F is None or s.h is None or s.fluid is None:
            raise ValueError("SurfaceCondenserBehavior : Inlet (vapeur) doit porter fluid, h, F")
        T_wi = ThermoPropsSI('T', 'P', w.P, 'H', w.h, w.fluid)
        C = w.F * ThermoPropsSI('C', 'P', w.P, 'H', w.h, w.fluid)
        ntu = UA / C
        eps = effectiveness(ntu, 0.0, 'counterflow')     # C* = 0 : 1 - exp(-NTU)

        def gap(T):
            return self._run(T, s.fluid).Q_cond_W - eps * C * (T - T_wi)

        T_lo = T_wi + 1e-6
        T_hi = min(T_wi + 150.0, 640.0)
        if gap(T_lo) <= 0:
            raise ValueError("SurfaceCondenserBehavior : la vapeur ne cede aucune chaleur "
                             "au-dessus de l'eau d'entree")
        if gap(T_hi) >= 0:
            raise ValueError("SurfaceCondenserBehavior : pas de pression de condensation "
                             "jusqu'a T_sat = %.1f degC (UA trop faible ?)" % (T_hi - 273.15))
        T = brentq(gap, T_lo, T_hi, xtol=1e-9, rtol=1e-12, maxiter=200)
        sp = self._run(T, s.fluid)
        self.residual_W = abs(sp.Q_cond_W - eps * C * (T - T_wi))

        self.UA_used = UA
        self.NTU = ntu
        self.P_cond_bar = sp.P_cond_bar
        self.T_sat_degC = sp.T_sat_degC
        self.Q_cond_W = sp.Q_cond_W
        self.T_water_out_C = sp.T_water_out_C
        self.df = build_df(self, {
            'method': self.method,
            'UA_kW_K': round(UA / 1e3, 4),
            'NTU': round(ntu, 5),
            'P_cond_bar': round(self.P_cond_bar, 6),
            'T_sat_degC': round(self.T_sat_degC, 4),
            'Q_cond_kW': round(self.Q_cond_W / 1e3, 3),
            'T_water_out_degC': round(self.T_water_out_C, 4),
            'residual_W': self.residual_W,
        }, name='SurfaceCondenserBehavior')
        return self


class SurfaceCondenserDesign:
    """Condenseur de surface -- DESIGN (consigne + U -> surface et faisceau).

    A = Q / (U DTLM) (Rao 2011 eq. 30.21, DTLM eq. 30.22) ; U impose ou forme
    HEI (C_HEI sqrt(V) F_w F_m F_c, eq. 30.23, constantes a fournir) ; nombre de
    tubes par passe = debit d'eau / (rho V pi d_i^2 / 4) ; longueur droite =
    A / (n_passes N pi d_o).

    VALIDATION : Cengel & Ghajar (2015) Example 11-3 p. 667-668 : A = 45,11 m2
    pour 45 (+0,25 %).
    """

    INTERFACE = {
        'titre': 'Condenseur de surface (dimensionnement)',
        'entrees': ['Inlet', 'Water_Inlet'],
        'sorties': ['Outlet', 'Water_Outlet'],
        'exemple_entrees': [
            {'fluide': 'water', 'debit_kg_s': 10.0, 't_c': 45, 'p_bar': 0.08},
            {'fluide': 'water', 'debit_kg_s': 600.0, 't_c': 20, 'p_bar': 2.5},
        ],
        'parametres': [
            {'k': 'P_cond_bar', 'l': 'Pression de condensation visée', 'u': 'bar', 'defaut': 0.08},
            {'k': 'T_water_out_degC', 'l': "Température de sortie d'eau visée (None = débit d'eau donné)", 'u': '°C', 'defaut': None},
            {'k': 'subcooling', 'l': 'Sous-refroidissement du condensat', 'u': 'K', 'defaut': 0.0},
            {'k': 'U', 'l': "Coefficient d'échange global", 'u': 'W/(m2.K)', 'defaut': 3000.0},
            {'k': 'C_HEI', 'l': 'Constante HEI (remplace U si donnée)', 'u': 'W/(m2.K)/(m/s)^0.5', 'defaut': None},
            {'k': 'F_w', 'l': "Facteur HEI de température d'entrée d'eau", 'u': '-', 'defaut': 1.0},
            {'k': 'F_m', 'l': 'Facteur HEI de matériau et épaisseur de tube', 'u': '-', 'defaut': 1.0},
            {'k': 'F_c', 'l': 'Facteur de propreté', 'u': '-', 'defaut': 1.0},
            {'k': 'V_water', 'l': "Vitesse de l'eau dans les tubes", 'u': 'm/s', 'defaut': 2.0},
            {'k': 'd_o', 'l': 'Diamètre extérieur de tube', 'u': 'm', 'defaut': 0.0254},
            {'k': 'd_i', 'l': 'Diamètre intérieur de tube', 'u': 'm', 'defaut': 0.0229},
            {'k': 'n_passes', 'l': 'Nombre de passes côté eau', 'u': '-', 'defaut': 1},
        ],
        'choix': [],
        'resultats': [
            {'k': 'A_required', 'l': "Surface d'échange requise", 'u': 'm2'},
            {'k': 'U_used', 'l': 'Coefficient global retenu', 'u': 'W/(m2.K)'},
            {'k': 'N_tubes_per_pass', 'l': 'Nombre de tubes par passe', 'u': '-'},
            {'k': 'L_tube', 'l': 'Longueur droite de tube', 'u': 'm'},
            {'k': 'Q_cond_W', 'l': 'Puissance de condensation', 'u': 'W'},
            {'k': 'F_water', 'l': "Débit d'eau de refroidissement", 'u': 'kg/s'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.SP = Object()
        self.Inlet = self.SP.Inlet
        self.Outlet = self.SP.Outlet
        self.Water_Inlet = self.SP.Water_Inlet
        self.Water_Outlet = self.SP.Water_Outlet

        self.P_cond_bar = None
        self.T_water_out_degC = None
        self.subcooling = 0.0
        self.U = None
        self.C_HEI = None
        self.F_w = 1.0
        self.F_m = 1.0
        self.F_c = 1.0
        self.V_water = 2.0
        self.d_o = 0.0254
        self.d_i = 0.0229
        self.n_passes = 1

        self.A_required = None
        self.U_used = None
        self.N_tubes_per_pass = None
        self.L_tube = None
        self.Q_cond_W = None
        self.F_water = None
        self.df = None

    @vider_si_refus
    def calculate(self):
        # Un calcul refusé ne laisse pas les résultats du calcul précédent.
        for r in self.INTERFACE['resultats']:
            setattr(self, r['k'], None)
        self.df = None
        sp = self.SP
        sp.P_cond_bar = self.P_cond_bar
        sp.T_water_out_degC = self.T_water_out_degC
        sp.subcooling = self.subcooling
        sp.Timestamp = self.Timestamp
        sp.calculate()
        if self.C_HEI is not None:
            if self.V_water is None or self.V_water <= 0:
                raise ValueError("SurfaceCondenserDesign : V_water > 0 requis avec C_HEI")
            U = self.C_HEI * math.sqrt(self.V_water) * self.F_w * self.F_m * self.F_c
        else:
            if self.U is None or self.U <= 0:
                raise ValueError("SurfaceCondenserDesign : U > 0 ou C_HEI requis")
            U = float(self.U)
        self.U_used = U
        self.Q_cond_W = sp.Q_cond_W
        self.F_water = sp.F_water
        if sp.DTLM is None:
            raise ValueError(
                "SurfaceCondenserDesign : croisement de temperatures (T_sat %.2f degC, "
                "sortie d'eau %.2f degC) -- consigne irrealisable"
                % (sp.T_sat_degC, sp.T_water_out_C))
        self.A_required = sp.Q_cond_W / (U * sp.DTLM)
        # Locales d'abord : un calcul sans vitesse d'eau ne garde pas le nombre de tubes du calcul precedent.
        n_tubes = l_tube = None
        if self.V_water and self.d_i and self.d_o and self.n_passes:
            w = self.Water_Inlet
            rho = ThermoPropsSI('D', 'P', w.P, 'H', w.h, w.fluid)
            n_tubes = sp.F_water / (rho * self.V_water * math.pi * self.d_i ** 2 / 4.0)
            l_tube = self.A_required / (self.n_passes * n_tubes * math.pi * self.d_o)
        self.N_tubes_per_pass = n_tubes
        self.L_tube = l_tube
        self.df = build_df(self, {
            'Q_cond_kW': round(self.Q_cond_W / 1e3, 3),
            'DTLM_K': round(sp.DTLM, 4),
            'U_W_m2K': round(U, 3),
            'A_required_m2': round(self.A_required, 4),
            'N_tubes_per_pass': None if n_tubes is None else round(n_tubes, 2),
            'L_tube_m': None if l_tube is None else round(l_tube, 4),
        }, name='SurfaceCondenserDesign')
        return self
