"""Couple NH3-LiNO3 (ammoniac-nitrate de lithium) -- fournisseur de proprietes.

Avantage vs NH3-H2O : le LiNO3 est NON VOLATIL -> pas besoin de rectifieur (la
vapeur est de l'ammoniac pur), comme LiBr-H2O mais avec l'ammoniac comme refrigerant.

Deux modeles. Depuis le 23/12/2026 (VB39), le DEFAUT est 'infante_ferreira_1984'
(quantitatif) ; 'raoult' est l'ancien defaut, garde en option, bit pour bit.

MODELE 'raoult' (premier ordre, DOCUMENTE) : equilibre par activite de type Raoult ideal
sur l'ammoniac -> p_NH3 = a * Psat_NH3(T), a ~ fraction molaire d'ammoniac ; enthalpie
= melange ideal (NH3 liquide CoolProp + LiNO3 sensible). Reference NH3 liq 0 degC.

⚠️ SIMPLIFIE : donne un cycle physique (a absorbeur froid) mais N'EST PAS quantitatif.
A 25 °C et 354 kPa il rend 11,9 % de NH3 pour 53,51 % publiés (Sun 1998, Table 4).

MODELE 'infante_ferreira_1984' (06/12/2026, défaut depuis le 23/12/2026) :
« NH3-LiNO3 » ou « NH3-LiNO3 (Infante Ferreira 1984) » dans ``get_pair``.
X = fraction massique de NH3, T en °C, P en kPa, coefficients relus sur l'image
des pages de l'article :
  * pression d'équilibre, éq. (11) p. 232 :
    ln P = 16,29 + 3,859 (1−X)³ + (−2802 − 4192 (1−X)³) / (T + 273,16),
    inversée exactement pour X ; précision dégradée au-dessus de X = 0,55 (p. 232) ;
  * chaleur massique, éq. (16) p. 233 (kJ/kg/K) :
    cp = 1,15125 + 3,382678 X + (0,2198e-2 + 0,4793e-2 X) T + 0,118e-3 X T² ;
  * enthalpie, éq. (17)-(18) p. 233 : h = 1570 (0,54 − X)² − 215 + ∫₀ᵀ cp dT
    (X < 0,54), h = 689 (X − 0,54)^1,5 − 215 + ∫₀ᵀ cp dT (X > 0,54) ;
    zéro : NH3 liquide saturé à 0 °C, la référence de ``h_vap`` et
    ``h_liq_refrig`` ci-dessous, donc des bilans cohérents ;
  * cristallisation, éq. (1)-(10) p. 231-232 (VB39, 23/12/2026) :
    ``temperature_cristallisation(X)`` inverse la branche de l'intervalle de X.
    ``verifier_solution`` REFUSE une solution plus froide ; le générateur,
    l'absorbeur et l'échangeur de solution l'appellent. Attribut
    ``cristallisation = 'ignoree'`` : calcul d'avant, sans contrôle.

LIMITES de la courbe de cristallisation : l'éq. (2) (0,2911 < X < 0,3000) s'écrit
XCRIS = X et ne donne aucune température ; on retient la borne haute de ses deux
voisines (26,7 °C, éq. 1 à X = 0,2911), côté sûr. Les branches ne se raccordent
pas exactement (jusqu'à 5,1 K, à X = 0,6434). Sous X = 0,20 l'article annonce de
grandes erreurs (p. 232). Le modèle 'raoult' n'est PAS contrôlé : ses fractions ne
sont pas quantitatives.

VAPEUR : ``h_vap(T)`` = NH3 saturé à T ; ``h_vap(T, P_kPa)`` = NH3 surchauffé à
(T, P), l'état réel en sortie de générateur (VB39).

VALIDATION
----------
Sun 1998 (`sun_1998`), cycle NH3-LiNO3 du Table 4 p. 362 (Tg 100, Tc 30,
Ta 25, Te −5 °C, échangeur 80 %), calculé avec ces mêmes équations
(`infante_ferreira_1984`) : X sortie absorbeur 53,51 % (rendu 53,56), sortie
générateur 38,49 % (38,46) ; h = −139,11 / 103,45 / −74,89 kJ/kg aux états
(5), (8), (10), rendus à 0,01 kJ/kg. Test :
``test/ThermodynamicCycles/AbsorptionChiller/test_nh3lino3_infante_ferreira_sun_1998.py``.
Cycle complet rejoué par la scène PyqtSimulator « 2 - Froid et cryogenie /
Absorption NH3-LiNO3 (Sun 1998 tab. 4 et 5) ». Écart déclaré, non corrigé :
Sun donne NH3 pur sur la référence ASHRAE (198,79 kJ/kg à 0 °C, son Table 1)
et la solution sur celle d'Infante Ferreira (0) ; ses Qg et Qa (Table 5)
portent donc m1 · 198,79 de trop, et son COP 0,6247 est celui de références
mêlées. Second écart, de sens contraire : Sun prend en sortie de générateur la
vapeur SATURÉE à 100 °C (son éq. 17, h1 = 1448,44 kJ/kg), pas la vapeur à 100 °C
et 1166,92 kPa. Vapeur surchauffée et références cohérentes : COP 0,614.

Vapeur surchauffée : Tillner-Roth & Friend 1998 (`tillner_roth_friend_1998`),
Table 5 p. 88-90, ammoniac, h(T, P) − h'(0 °C) à 0,4 kJ/kg près de 75 à 125 °C et de
0,5 à 1,5 MPa. Test : ``test/Reference/test_vb39_absorption_ammoniac.py``.
"""
import math
from CoolProp.CoolProp import PropsSI

_M_NH3 = 0.017031     # kg/mol
_M_LINO3 = 0.068946   # kg/mol
_CP_LINO3 = 1.73      # kJ/kg/K (nitrate de lithium, ordre de grandeur)
_H0_NH3 = PropsSI('H', 'T', 273.15, 'Q', 0, 'ammonia') / 1000.0   # ref NH3 liq 0 C


def _xmole_to_w(x):
    m_nh3 = x * _M_NH3
    m_salt = (1.0 - x) * _M_LINO3
    return m_nh3 / (m_nh3 + m_salt)


_MODELES = ('raoult', 'infante_ferreira_1984')


class NH3LiNO3Pair:
    name = "NH3-LiNO3"
    refrigerant = "ammonia"
    #: h(référence CoolProp) − h(référence du couple), kJ/kg. Le couple compte
    #: l'enthalpie depuis NH3 liquide saturé à 0 °C (zéro d'Infante Ferreira
    #: 1984, p. 233) ; CoolProp y place 345,67 kJ/kg. Les nœuds Générateur et
    #: Absorbeur convertissent la vapeur échangée avec le circuit CoolProp
    #: (condenseur, évaporateur) par ce décalage (06/12/2026).
    h_offset_coolprop_kJ = _H0_NH3

    def __init__(self, model='infante_ferreira_1984', cristallisation='refus'):
        if model not in _MODELES:
            raise ValueError("NH3LiNO3Pair : modèle inconnu %r (%s)" % (model, ", ".join(_MODELES)))
        if cristallisation not in ('refus', 'ignoree'):
            raise ValueError("NH3LiNO3Pair : cristallisation inconnue %r ('refus' ou "
                             "'ignoree')" % (cristallisation,))
        self.model = model
        self.cristallisation = cristallisation
        if model == 'raoult':
            self.name = "NH3-LiNO3 (Raoult)"
        if model == 'infante_ferreira_1984':
            from ThermodynamicCycles.References import cite
            self.name = "NH3-LiNO3 (Infante Ferreira 1984)"
            self.citations = [cite('infante_ferreira_1984', page='231-233',
                                   note='éq. (1)-(10), (11), (16), (17), (18)')]

    # --- Cristallisation, Infante Ferreira 1984 éq. (1)-(10) p. 231-232 ---
    @staticmethod
    def temperature_cristallisation(w):
        """Température (°C) sous laquelle une solution à w (fraction massique de
        NH3) cristallise : branche de l'intervalle de w, inversée en T."""
        X = w
        if not 0.0 <= X <= 1.0:
            raise ValueError("NH3-LiNO3 : fraction massique %r hors de [0, 1]" % (w,))
        if 0.2911 < X < 0.3000:                 # éq. (2), X = X : borne haute, éq. (1)
            X = 0.2911
        if X <= 0.2911:                         # éq. (1)
            a, b, c = -0.272e-5, -0.34e-3, 0.3021 - X
            return (-b - math.sqrt(b * b - 4 * a * c)) / (2 * a)
        if X <= 0.3076:                         # éq. (3)
            return (0.3152 - X) / 0.608e-3
        if X <= 0.3362:                         # éq. (4)
            return (X - 0.12885) / 0.143e-1
        if X <= 0.4304:                         # éq. (5)
            return (0.41318 - X) / 0.5402e-2
        if X <= 0.5072:                         # éq. (6)
            a, b, c = 0.854e-3, 0.69e-2, 0.443413 - X
            return (-b + math.sqrt(b * b - 4 * a * c)) / (2 * a)
        if X <= 0.6434:                         # éq. (7)
            a, b, c = -0.19e-4, -0.3126e-2, 0.527643 - X
            return (-b - math.sqrt(b * b - 4 * a * c)) / (2 * a)
        if X <= 0.6649:                         # éq. (8)
            return (0.40761 - X) / 0.4605e-2
        if X <= 0.7826:                         # éq. (9), T < 0
            return -math.sqrt((X - 0.57452) / 0.309e-4)
        return (X - 6.7214) / 0.7378e-1         # éq. (10)

    def verifier_solution(self, T, w, lieu="solution"):
        """Refuse (ValueError) une solution plus froide que sa cristallisation."""
        if self.model != 'infante_ferreira_1984' or self.cristallisation == 'ignoree':
            return
        T_cris = self.temperature_cristallisation(w)
        if T < T_cris:
            raise ValueError(
                "NH3-LiNO3 : cristallisation du nitrate de lithium, %s. La solution à "
                "%.4f de NH3 est à %.2f °C et cristallise sous %.2f °C (Infante Ferreira "
                "1984, éq. 1 à 10). Baisser la température du générateur ou l'efficacité "
                "de l'échangeur de solution." % (lieu, w, T, T_cris))

    # --- Infante Ferreira 1984 -----------------------------------------
    @staticmethod
    def _if84_w(T_degC, P_kPa):
        """Inverse exacte de l'éq. (11) : X tel que P(T, X) = P."""
        Tk = T_degC + 273.16                        # 0.27316E+3 dans l'éq. (11)
        u = (math.log(P_kPa) * Tk - 16.29 * Tk + 2802.0) / (3.859 * Tk - 4192.0)
        if not 0.0 <= u <= 1.0:
            raise ValueError(
                "NH3-LiNO3 (Infante Ferreira 1984) : aucun équilibre à %.2f °C et "
                "%.2f kPa ((1-X)^3 = %.4f hors de [0, 1])" % (T_degC, P_kPa, u))
        return 1.0 - u ** (1.0 / 3.0)

    @staticmethod
    def _if84_cp(T, X):
        return 1.15125 + 3.382678 * X + (0.2198e-2 + 0.4793e-2 * X) * T + 0.118e-3 * X * T ** 2

    @staticmethod
    def _if84_h(T, X):
        int_cp = ((1.15125 + 3.382678 * X) * T + (0.2198e-2 + 0.4793e-2 * X) * T ** 2 / 2.0
                  + 0.118e-3 * X * T ** 3 / 3.0)
        if X < 0.54:
            return 1570.0 * (0.54 - X) ** 2 - 215.0 + int_cp
        return 689.0 * (X - 0.54) ** 1.5 - 215.0 + int_cp

    def P_evap(self, T_e):
        return PropsSI('P', 'T', T_e + 273.15, 'Q', 1, 'ammonia') / 1000.0

    def P_cond(self, T_c):
        return PropsSI('P', 'T', T_c + 273.15, 'Q', 1, 'ammonia') / 1000.0

    def _w_from_equilibrium(self, T_degC, P_kPa):
        """Fraction massique NH3 telle que a(x)*Psat_NH3(T) = P (Raoult ideal, a=x_mole)."""
        if self.model == 'infante_ferreira_1984':
            return self._if84_w(T_degC, P_kPa)
        Psat = PropsSI('P', 'T', T_degC + 273.15, 'Q', 1, 'ammonia') / 1000.0
        x_mole = min(max(P_kPa / Psat, 1e-3), 0.999)
        return _xmole_to_w(x_mole)

    def w_rich(self, T_abs, P_evap_kPa):
        return self._w_from_equilibrium(T_abs, P_evap_kPa)

    def w_poor(self, T_gen, P_cond_kPa):
        return self._w_from_equilibrium(T_gen, P_cond_kPa)

    def h_sol(self, T, w):
        if self.model == 'infante_ferreira_1984':
            return self._if84_h(T, w)
        h_nh3 = PropsSI('H', 'T', T + 273.15, 'Q', 0, 'ammonia') / 1000.0 - _H0_NH3
        return w * h_nh3 + (1.0 - w) * _CP_LINO3 * T

    def h_vap(self, T, P_kPa=None):
        """Vapeur de NH3 (kJ/kg) : saturée à T, ou surchauffée à (T, P_kPa)."""
        if P_kPa is None:
            return PropsSI('H', 'T', T + 273.15, 'Q', 1, 'ammonia') / 1000.0 - _H0_NH3
        Psat = PropsSI('P', 'T', T + 273.15, 'Q', 1, 'ammonia') / 1000.0
        if P_kPa > Psat * (1.0 + 1e-6):
            raise ValueError("NH3-LiNO3 : à %.2f °C et %.2f kPa l'ammoniac est liquide "
                             "(saturation : %.2f kPa)" % (T, P_kPa, Psat))
        if P_kPa > Psat * (1.0 - 1e-6):         # sur la saturation, (T, P) est ambigu
            return self.h_vap(T)
        return PropsSI('H', 'T', T + 273.15, 'P', P_kPa * 1000.0, 'ammonia') / 1000.0 - _H0_NH3

    def cp_sol(self, T, w):
        if self.model == 'infante_ferreira_1984':
            return self._if84_cp(T, w)
        dT = 1.0
        return (self.h_sol(T + dT, w) - self.h_sol(T - dT, w)) / (2 * dT)

    def h_liq_refrig(self, T):
        return PropsSI('H', 'T', T + 273.15, 'Q', 0, 'ammonia') / 1000.0 - _H0_NH3
