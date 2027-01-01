"""Couples de travail pour machines a absorption -- fournisseurs de proprietes.

Un "WorkingPair" abstrait le couple absorbant-refrigerant afin que les composants
modulaires (Desorber, Absorber, SolutionHEX) fonctionnent a l'IDENTIQUE pour
n'importe quel couple (LiBr-H2O, NH3-H2O, NH3-LiNO3...). Tout est exprime en
FRACTION MASSIQUE DE REFRIGERANT w (uniforme quel que soit le couple) :

    - w_rich(T_abs, P_evap) : solution quittant l'absorbeur, RICHE en refrigerant ;
    - w_poor(T_gen, P_cond) : solution quittant le generateur, PAUVRE en refrigerant ;
    - h_sol(T, w)           : enthalpie de la solution (kJ/kg, ref. coherente) ;
    - h_vap(T, P_kPa=None)  : enthalpie de la vapeur de refrigerant (kJ/kg) ; saturee
      a T sans pression, SURCHAUFFEE a (T, P) si P est donnee (generateur, VB39) ;
    - verifier_solution(T, w, lieu) [facultatif] : refuse une solution cristallisee ;
    - cp_sol(T, w)          : chaleur massique de la solution (kJ/kg/K) ;
    - P_evap(T_e), P_cond(T_c) : pressions de saturation du refrigerant (kPa).

Bilans generiques (absorbant non volatil conserve, vapeur ~ refrigerant pur) :
    m_rich*(1-w_rich) = m_poor*(1-w_poor)      (absorbant)
    m_refrig = m_rich - m_poor
"""
from ThermodynamicCycles.AbsorptionChiller import LiBrH2O
from CoolProp.CoolProp import PropsSI


# ============================================================
class LiBrH2OPair:
    """LiBr-H2O : refrigerant = eau, absorbant = LiBr (non volatil). w = fraction d'EAU.

    VALIDATION (09/12/2026, VA68) : ASHRAE Handbook-Fundamentals 2021 (SI),
    ch. 2, Table 10 p. 2.19 (``ashrae_fundamentals_2021``, relu), points
    d'etat du cycle double effet (solution saturee, t, p, x publies) :

        point  t (degC)  p (kPa)  x (%)   h publie  h_sol    x d'equilibre
        1      42,4      0,88     59,5    117,7     116,7    59,40
        11     85,6      8,36     59,5    201,8     199,7    59,13
        4      97,8      8,36     64,6    247,3     244,8    64,23
        14     170,7     111,8    64,6    378,8     374,3    63,88

    h_sol a 4,5 kJ/kg (1,2 %) pres, titre d'equilibre (w_rich) a 0,72 point
    pres, croissant avec t (l'ouvrage resout avec Hellman et Grossman 1996, la
    classe avec les equations du ch. 30 via Thermoptim). Eau : h_vap(5 degC)
    2510,4 pour 2510,8 ; h_liq(42,4) 177,5 pour 177,4 ; h_liq(102,8) 430,3
    pour 430,6. Les coefficients ``_ASHRAE_A/B/C`` de l'enthalpie (module
    LiBrH2O) restent SANS CITATION RELUE : Kaita 2001 (detenu, relu) publie
    une autre forme (eq. 8 p. 379), et aucune couche texte du ch. 30 ne les
    porte ; la table 10 valide leur resultat.
    Test : test/ThermodynamicCycles/test_libr_h2o_pair_ashrae_2021_table10.py.
    """
    name = "LiBr-H2O"
    refrigerant = "water"

    def P_evap(self, T_e):   # kPa ; T_e < 0 degC refuse (l'eau gele)
        LiBrH2O.verifier_evaporateur(T_evap_degC=T_e)
        return PropsSI('P', 'T', T_e + 273.15, 'Q', 1, 'water') / 1000.0

    def P_cond(self, T_c):
        return PropsSI('P', 'T', T_c + 273.15, 'Q', 1, 'water') / 1000.0

    def w_rich(self, T_abs, P_evap_kPa):
        LiBrH2O.verifier_evaporateur(P_evap_kPa=P_evap_kPa)
        X = LiBrH2O.concentration(T_abs, LiBrH2O.refrig_temp_from_pressure(P_evap_kPa))
        return 1.0 - X / 100.0                    # eau = 1 - LiBr

    def w_poor(self, T_gen, P_cond_kPa):
        X = LiBrH2O.concentration(T_gen, LiBrH2O.refrig_temp_from_pressure(P_cond_kPa))
        return 1.0 - X / 100.0

    def h_sol(self, T, w):
        return LiBrH2O.enthalpy_ashrae(T, (1.0 - w) * 100.0)      # ASHRAE, ref eau 0 C

    def h_vap(self, T, P_kPa=None):
        # 2501 + 1,88 T : vapeur deja surchauffee, independante de P (2695,6 kJ/kg
        # contre 2694,1 par CoolProp a 103,5 degC et 10,2 kPa).
        return LiBrH2O.water_vapor_enthalpy(T)

    def cp_sol(self, T, w):
        return LiBrH2O.solution_cp(T, (1.0 - w) * 100.0) / 1000.0

    def h_liq_refrig(self, T):
        return LiBrH2O.water_liquid_enthalpy(T)


# ============================================================
class NH3H2OPair:
    """NH3-H2O : refrigerant = NH3, absorbant = eau. w = fraction massique de NH3.
    (Les deux corps sont volatils -> vapeur non pure ; on suppose ici un rectifieur
    ideal delivrant du NH3 quasi pur ; l'enthalpie du liquide vient du module
    AmmoniaWater, referencee de facon coherente avec sa vapeur.)

    VALIDATION (07/12/2026) : proprietes de Patek & Klomfar 1995 (module AmmoniaWater,
    coefficients relus sur l'article, Table 5 i = 9 corrige). w_rich / w_poor
    retrouvent les points de bulle de Tillner-Roth & Friend 1998 (Table 4 p. 79 et 82,
    10 a 130 C, 47 kPa a 1,94 MPa) a 4,7e-3 pres en fraction massique jusqu'a
    1,4 MPa, 8,2e-3 au-dela (130 C, 1,85 MPa : ecart declare) ; h_sol = eq. (9)
    (7,4 kJ/kg de la formulation de 1998 apres decalage de reference, ecart declare).
    Test : test/ThermodynamicCycles/AmmoniaWater/test_ammoniawater_patek_klomfar_1995.py ;
    scene : json/2 - Froid et cryogenie/Absorption NH3-H2O (Tillner-Roth 1998 tab. 4).json.
    Ecart connu (inchange) : h_vap sur la reference de Patek & Klomfar (NH3 liquide
    ~0 a 0 C), pas sur celle de CoolProp utilisee par le condenseur et l'evaporateur.

    VAPEUR SURCHAUFFEE (VB39, 23/12/2026) : h_vap(T, P_kPa), meme vapeur a 0,995 en
    fraction molaire que h_vap(T), que l'eq. (10) ne donne que SATUREE. Melange
    ideal : NH3 a (T, P), eau a (T, pression partielle), CoolProp, references NH3
    liquide 0 C (comme h_liq_refrig) et eau liquide au point triple. Contre
    Tillner-Roth & Friend 1998, Table 5 p. 88-90 : NH3 pur a 0,4 kJ/kg pres (75 a
    125 C, 0,5 a 1,5 MPa) ; xi = 0,8 (125-150 C, 0,8-1,5 MPa) : +11 a +17 kJ/kg,
    enthalpie de melange negligee, ECART DECLARE, sans portee a 0,5 % d'eau
    (y = 0,995). Decalage de reference de 0,59 kJ/kg avec h_vap(T) (eq. 9 a 0 C).
    Test : test/Reference/test_vb39_absorption_ammoniac.py."""
    name = "NH3-H2O"
    refrigerant = "ammonia"

    def __init__(self):
        from ThermodynamicCycles.AmmoniaWater import AmmoniaWater as AW
        from ThermodynamicCycles.References import cite
        self.AW = AW
        self.citations = [cite('patek_klomfar_1995', page='230-231', note='eq. (6), (9), (10)'),
                          cite('tillner_roth_friend_1998', table='4', page='79, 82',
                               note='points de bulle de validation')]

    def P_evap(self, T_e):
        return PropsSI('P', 'T', T_e + 273.15, 'Q', 1, 'ammonia') / 1000.0

    def P_cond(self, T_c):
        return PropsSI('P', 'T', T_c + 273.15, 'Q', 1, 'ammonia') / 1000.0

    def _w_from_bubble(self, T_degC, P_kPa):
        """Fraction massique NH3 du liquide dont la T de bulle a P vaut T (bissection)."""
        P = P_kPa * 1000.0
        lo, hi = 0.001, 0.999
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            Tb = self.AW.T_bubble(P, self.AW.mass_to_mole(mid)) - 273.15
            # plus de NH3 -> T de bulle plus basse
            if Tb > T_degC:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)

    def w_rich(self, T_abs, P_evap_kPa):
        return self._w_from_bubble(T_abs, P_evap_kPa)      # riche en NH3 (absorbeur)

    def w_poor(self, T_gen, P_cond_kPa):
        return self._w_from_bubble(T_gen, P_cond_kPa)      # pauvre en NH3 (generateur)

    def h_sol(self, T, w):
        return self.AW.h_liquid(T + 273.15, self.AW.mass_to_mole(w)) / 1000.0

    #: fraction molaire de NH3 de la vapeur (rectifieur ideal, HYPOTHESE)
    y_vapeur = 0.995

    def h_vap(self, T, P_kPa=None):
        # vapeur ~ NH3 quasi pur (rectifieur ideal) -> y proche de 1
        y = self.y_vapeur
        if P_kPa is None:
            return self.AW.h_vapor(T + 273.15, y) / 1000.0           # saturee a T
        T_rosee = self.AW.T_dew(P_kPa * 1000.0, y) - 273.15
        if T < T_rosee:
            raise ValueError(
                "NH3-H2O : à %.2f °C et %.2f kPa, la vapeur (y = %.3f) est sous sa "
                "température de rosée (%.2f °C)" % (T, P_kPa, y, T_rosee))
        w = self.AW.mole_to_mass(y)
        h_nh3 = (PropsSI('H', 'T', T + 273.15, 'P', P_kPa * 1000.0, 'ammonia')
                 - PropsSI('H', 'T', 273.15, 'Q', 0, 'ammonia')) / 1000.0
        h_eau = PropsSI('H', 'T', T + 273.15, 'P', (1.0 - y) * P_kPa * 1000.0, 'water') / 1000.0
        return w * h_nh3 + (1.0 - w) * h_eau

    def cp_sol(self, T, w):
        dT = 1.0
        return (self.h_sol(T + dT, w) - self.h_sol(T - dT, w)) / (2 * dT)

    def h_liq_refrig(self, T):
        return PropsSI('H', 'T', T + 273.15, 'Q', 0, 'ammonia') / 1000.0 \
            - PropsSI('H', 'T', 273.15, 'Q', 0, 'ammonia') / 1000.0    # ref 0 C


# ============================================================
def get_pair(name):
    """Fabrique un fournisseur de couple par son nom.

    « NH3-LiNO3 » rend le modele d'Infante Ferreira 1984 depuis le 23/12/2026 (VB39).
    L'ancien modele (Raoult ideal, NON quantitatif : 11,9 % de NH3 a 25 °C et
    354 kPa pour 53,51 % chez Sun 1998, Table 4) reste sous « NH3-LiNO3 (Raoult) »."""
    key = str(name).lower().replace('-', '').replace('_', '').replace(' ', '')
    if key in ('librh2o', 'librwater', 'libr'):
        return LiBrH2OPair()
    if key in ('nh3h2o', 'ammoniawater', 'ammoniah2o'):
        return NH3H2OPair()
    if key in ('nh3lino3(infanteferreira1984)', 'nh3lino3infanteferreira1984',
               'nh3lino3', 'ammonialithiumnitrate'):
        from ThermodynamicCycles.AbsorptionChiller.WorkingPairs_NH3LiNO3 import NH3LiNO3Pair
        return NH3LiNO3Pair(model='infante_ferreira_1984')
    if key in ('nh3lino3(raoult)', 'nh3lino3raoult'):
        from ThermodynamicCycles.AbsorptionChiller.WorkingPairs_NH3LiNO3 import NH3LiNO3Pair
        return NH3LiNO3Pair(model='raoult')
    raise ValueError(f"couple inconnu '{name}' (LiBr-H2O, NH3-H2O, NH3-LiNO3, "
                     "NH3-LiNO3 (Infante Ferreira 1984), NH3-LiNO3 (Raoult))")
