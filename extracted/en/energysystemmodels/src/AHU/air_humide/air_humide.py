"""air_humide -- proprietes de l'air humide (psychrometrie ASHRAE).

SOURCE
------
ASHRAE Handbook-Fundamentals, **2021 SI**, ch.1 *Psychrometrics* :
  - eq. (5) et (6), p.1.5 : pression de vapeur saturante, coefficients de
    Hyland & Wexler (1983) ;
  - p.1.10 : enthalpie specifique h = 1,006.t + W(2501 + 1,86.t) ;
  - p.1.1 : enveloppe de validite du modele de gaz parfait.

⚠️ La citation portee jusqu'ici par `Air_Pv_sat` visait l'edition **2013 SI**
et comportait deux coquilles, sur le nom de l'editeur et sur le titre du
chapitre. Elle est alignee sur la 2021 SI, edition arbitree de l'Epic 80.
**LES COEFFICIENTS SONT IDENTIQUES entre les deux editions** -- verifie un a
un : C1 = -5,674 535 9e3, C8 = -5,800 220 6e3, C10 = -4,864 023 9e-2,
C11 = 4,176 476 8e-5, C12 = -1,445 209 3e-8, C13 = 6,545 967 3.
L'alignement est donc PUREMENT DOCUMENTAIRE : aucune valeur ne change.

ENVELOPPE DE VALIDITE
---------------------
Le modele de GAZ PARFAIT employe ici reste a moins de **0,7 %** entre
**-50 et +50 degres C** (ASHRAE 2021 SI, p.1.1, d'apres Kuehn et al. 1998).

`validity_status()` SIGNALE le depassement, il ne bloque JAMAIS : plusieurs
modules d'ESM (SprayDryer, MVR) travaillent legitimement au-dela de 50 C, et
leur interdire l'acces casserait des calculs existants. C'est la meme regle
que `velocity_status()` de la story 80-6.

ECART D'EDITION ASSUME SUR LE RAPPORT DES MASSES MOLAIRES
---------------------------------------------------------
Ce fichier emploie **0,621 98** (= 18,015 28 / 28,964 5, editions
anterieures). L'eq. (8) de la 2021 SI imprime **0,621 945**
(= 18,015 268 / 28,966, l'air sec ayant ete redefini avec une teneur en CO2
projetee). Ecart sur W : **+0,005 6 %**, CONSTANT (verifie a 20, 30, 50 et
80 C).

La valeur n'est PAS modifiee : 0,005 6 % ne justifie pas de deplacer une
baseline figee, et le changement serait invisible partout sauf dans les
tests. Meme traitement que les constantes de Haaland 3,7 / 3,71 de la story
80-6 (0,015 %, documentees, non modifiees).

⚠️ `Air_xH2O` emploie une TROISIEME combinaison (Mdry = 28,965,
Mv = 18,015 28, soit 0,621 967), sans source identifiee. Egalement conservee.

AVERTISSEMENT SUR LA TABLE 3
-----------------------------
ASHRAE previent p.1.5 que les eq. (5)/(6) peuvent NE PAS coincider
exactement avec les valeurs de sa propre Table 3. Un golden ecrit sur la
Table 3 ne doit donc jamais etre teste a la precision machine.

BULBE HUMIDE -- DEFAUT CORRIGE LE 2026-11-09
------------------------------------------
`Air_T_wb` resolvait `h(t, W) = h(t*, Ws*)`, c'est-a-dire a ENTHALPIE
CONSTANTE. L'eq. (31) de la 2021 (p.1.10) impose `h + (Ws* - W).hw* = hs*` :
l'eau d'appoint injectee a t* apporte une enthalpie positive au-dessus de
0 C, donc le vrai t* est PLUS HAUT. L'ancien calcul sous-estimait t* de
-0,02 K a 10 C jusqu'a -0,36 K a 80 C.

L'ecart croit quand l'air est sec et chaud. Son consommateur est
`ThermodynamicCycles/CoolingTower` : une tour se caracterise par son APPROCHE
(t_eau_sortie - t*), typiquement 3 a 5 K, si bien qu'une erreur de 0,08 K sur
t* valait 1,7 a 2,7 % sur l'approche.

Le defaut est desormais l'eq. (31) (`method="ashrae_eq31"`) ; l'ancien calcul
reste disponible bit a bit (`method="legacy_isenthalpic"`). Arbitrage : regle
« corriger quand la source detenue contredit le code, garder le legacy,
mesurer l'ecart ». Mesures et exemple 1 d'ASHRAE (p.1.12) :
`test/AHU/test_air_humide_ashrae.py`.
"""

from math import*
import numpy as np


# --------------------------------------------------------------------------
# Enveloppe de validite -- ASHRAE 2021 SI, p.1.1 (Kuehn et al. 1998)
# --------------------------------------------------------------------------

IDEAL_GAS_T_MIN_C = -50.0
IDEAL_GAS_T_MAX_C = 50.0
IDEAL_GAS_MAX_DEVIATION = 0.007
"""Le modele de gaz parfait reste a moins de 0,7 % entre -50 et +50 C."""

MW_RATIO_LEGACY = 0.62198
"""Rapport des masses molaires employe par ce fichier (editions anterieures)."""

MW_RATIO_ASHRAE_2021 = 0.621945
"""Valeur de l'eq. (8) de la 2021 SI. Ecart +0,005 6 % -- NON appliquee."""


def validity_status(T_db):
    """Situe une temperature vis-a-vis de l'enveloppe de validite publiee.

    Rend 'ok' entre -50 et +50 C, 'hors_enveloppe' au-dela.

    ⚠️ STRICTEMENT INDICATIF. Aucune fonction de ce module n'appelle
    validity_status() pour brider un calcul : plusieurs modules d'ESM
    travaillent legitimement au-dela de 50 C. Signaler, jamais bloquer.

    ASHRAE 2021 SI, p.1.1, d'apres Kuehn et al. (1998).
    """
    if T_db is None:
        return 'inconnu'
    t = float(np.asarray(T_db).ravel()[0])
    if IDEAL_GAS_T_MIN_C <= t <= IDEAL_GAS_T_MAX_C:
        return 'ok'
    return 'hors_enveloppe'


def source_citation():
    """Citation formelle de la source, par le registre de la story 80-1.

    L'import est PARESSEUX : `air_humide` vit sous src/AHU/ et le registre
    sous src/ThermodynamicCycles/. Un import en tete de module creerait un
    couplage entre deux paquets pour une seule chaine de caracteres -- le
    meme piege que la story 80-10 avait evite entre Aeraulic et Hydraulic.
    """
    from ThermodynamicCycles.References import cite
    return cite('ashrae_fundamentals_2021', chapter=1, page='1.5',
                note='eq. (5) et (6), Hyland & Wexler 1983')



def Air_xH2O(T_db=None,T_wb=None,RH=None,w=None,h=None):
      Mdry=28.965
      Mv=18.01528
      if (T_wb is not None and w is None):
        w=Air_w(T_db=T_db,T_wb=T_wb)
      if RH is not None:
        w=Air_w(T_db=T_db,RH=RH)     
      xH2O=w*Mdry/(w*Mdry+Mv*1000)
      return round(xH2O,4)

def Air_Pv_sat(T_db) :

#calcul de la pression de vapeur sat
# Reference : ASHRAE Handbook-Fundamentals 2021 SI, CHAPTER 1 PSYCHROMETRICS,
# Equations (5) et (6), p.1.5 -- equations de Hyland & Wexler (1983).
# (Story 80-18 : citation alignee sur l'edition 2021, arbitree par l'Epic 80.
#  L'ancienne visait la 2013 et portait deux coquilles, sur le nom de
#  l'editeur et sur le titre du chapitre. LES COEFFICIENTS SONT IDENTIQUES
#  entre les deux editions, verifie un a un : la reference change, aucune
#  valeur ne bouge.)
# Pv_sat = saturation pressure, Pa
# Tk = absolute temperature, K = °C + 273.15


	C1 = -5.6745359 * 10 ** 3
	C2 = 6.3925247 * 10 ** 0
	C3 = -9.677843 * 10 ** (-3)
	C4 = 6.2215701 * 10 ** (-7)
	C5 = 2.0747825 * 10 ** (-9)
	C6 = -9.484024 * 10 ** (-13)
	C7 = 4.1635019 * 10 ** (0)
	C8 = -5.8002206 * 10 ** (3)
	C9 = 1.3914993 * 10 ** (0)
	C10 = -4.8640239 * 10 ** (-2)
	C11 = 4.1764768 * 10 ** (-5)
	C12 = -1.4452093 * 10 ** (-8)
	C13 = 6.5459673 * 10 ** (0)

	# fsolve passe parfois un ndarray de taille 1 : ramener à un scalaire
	# pour que math.exp/log et la comparaison T_db < 0 fonctionnent.
	T_db = float(np.asarray(T_db).ravel()[0])

	Tk = T_db + 273.15

	if T_db < 0 : #valable entre -100 et 0 °C

		Pv_sat = exp(C1 / Tk + C2 + C3 * Tk + C4 * Tk ** 2 + C5 * Tk ** 3 + C6 * Tk ** 4 + C7 * log(Tk))
	else :  #valable entre 0 et 200 °C

		Pv_sat = exp(C8 / Tk + C9 + C10 * Tk + C11 * Tk ** 2 + C12 * Tk ** 3 + C13 * log(Tk))
		




	return Pv_sat




def Air_RH(w=None, P=101325.0, Pv_sat=None, T_db=None, T_wb=None, h=None,
           wet_bulb_method="ashrae_eq31"):
    """
    Calcule l'humidité relative (RH) en fonction des paramètres donnés.

    Args:
        w (float): Humidité absolue (g/kg).
        P (float): Pression atmosphérique en Pa (par défaut 101325 Pa).
        Pv_sat (float): Pression de vapeur saturée en Pa (facultatif si T_db est fourni).
        T_db (float): Température de bulbe sec en °C.
        T_wb (float): Température de bulbe humide en °C (facultatif).
        h (float): Enthalpie de l'air humide (facultatif).

    Returns:
        float: Humidité relative (RH) en pourcentage (%), arrondie à 2 décimales.
    """
    if w is not None and h is not None and T_db is None:
        # Si `w` n'est pas fourni mais `h` et `T_db` sont disponibles, calculer T_db.
        T_db = Air_T_db(w=w, h=h)
       
    
    if Pv_sat is None:
        if T_db is None:
            pass
        else:
            # Calculer Pv_sat à partir de T_db.
            Pv_sat = Air_Pv_sat(T_db)
    
    if w is None:
        if T_wb is None:
            raise ValueError("Either w or T_wb must be provided.")
        else:
            # Meme relation que `Air_T_wb` (eq. (31) par defaut).
            w = Air_w(T_db=T_db, T_wb=T_wb, wet_bulb_method=wet_bulb_method)
    
    # Calcul de la pression partielle de la vapeur d'eau (Pv).
    Pv = P * (w / 1000) / ((w / 1000) + 0.62198)
    
    # Calcul de l'humidité relative (RH).
    RH = (Pv / Pv_sat) * 100

    if Pv_sat is not None and w is not None:
        Pv = P * (w / 1000) / ((w / 1000) + 0.62198)
        RH = (Pv / Pv_sat) * 100

    if T_db is not None and w is not None:
        Pv = P * (w / 1000) / ((w / 1000) + 0.62198)
        RH = (Pv / Air_Pv_sat(T_db)) * 100
    
    return round(RH, 2)



RH_TOLERANCE = 0.05   # points d'HR : arrondis d'un air sature (comme FreshAir)


def Air_w(RH=None, P=101325.0, Pv_sat=None, T_db=None, h=None, T_wb=None,
          wet_bulb_method="ashrae_eq31"):
    """Humidite absolue w (g/kg air sec), arrondie a 1e-3.

    Depuis (T_db, T_wb) : ``wet_bulb_method="ashrae_eq31"`` (defaut depuis le
    2026-11-09) applique l'eq. (31) d'ASHRAE Fundamentals 2021 ch.1 p.1.10
    sous forme fermee -- eq. (33) au-dessus de 0 C, eq. (35) en dessous ;
    ``"legacy_isenthalpic"`` garde l'ancien calcul a enthalpie constante. Les
    deux sens (`Air_T_wb` et celui-ci) emploient la MEME relation.
    """
    # VB49 : une saisie hors de 0-100 % est refusee. Avec Pv_sat fourni, l'appelant peut etre
    # un solveur en cours d'iteration (Humidifier, fsolve depuis RH = 0) : pas de controle.
    if RH is not None and Pv_sat is None and not 0.0 <= RH <= 100.0 + RH_TOLERANCE:
        raise ValueError("Air_w : humidite relative RH = %r %% hors de 0-100 %%" % (RH,))

    # Calcul de la pression de vapeur saturée (Pv_sat) si elle n'est pas fournie

 
    if Pv_sat is None and T_db is not None:
       Pv_sat = Air_Pv_sat(T_db)

    # Calcul de l'humidité absolue à partir de l'humidité relative
    if RH is not None and Pv_sat is not None:
        Pv = Pv_sat * (RH / 100)
        
        if Pv < P:
            w = 0.62198 * Pv / (P - Pv) * 1000
        else:
            raise ValueError("Air_w : pression de vapeur %.6g Pa >= pression totale %.6g Pa (T_db = %s degC, "
                             "RH = %g %%) : au-dessus de l'ebullition, il n'y a plus d'air humide"
                             % (Pv, P, T_db, RH))

    # Calcul de l'humidité absolue à partir de la température de bulbe humide (T_wb)
    if T_wb is not None and wet_bulb_method == "legacy_isenthalpic":
        w_w = Air_w(RH=100, T_db=T_wb)  # Calculer l'humidité absolue à saturation (RH = 100)
        h = Air_h(T_db=T_wb, w=w_w)     # Calculer l'enthalpie de l'air humide à T_wb et w_w
        w = Air_w(h=h, T_db=T_db)       # Calculer w pour la température de bulbe sec T_db avec l'enthalpie h
    elif T_wb is not None:
        if wet_bulb_method not in WET_BULB_METHODS:
            raise ValueError("Air_w : methode %r inconnue, attendu l'une de %s"
                             % (wet_bulb_method, WET_BULB_METHODS))
        # eq. (31) avec h par (30) et hw* par (32)/(34), resolue en W : c'est
        # l'eq. (33) (resp. (35) sous 0 C) d'ASHRAE 2021 ch.1 p.1.10.
        Ws = Air_w(RH=100, P=P, T_db=T_wb) / 1000.0
        hw = _water_enthalpy_at(T_wb)
        W = ((Ws * (2501 + 1.86 * T_wb - hw) - 1.006 * (T_db - T_wb))
             / (2501 + 1.86 * T_db - hw))
        return round(W * 1000.0, 3)

    # Calcul de l'humidité absolue à partir de l'enthalpie (h) si elle est fournie
    if h is not None and T_db is not None:
        w = ((h - 1.006 * T_db) / (2501 + 1.86 * T_db)) * 1000

    # Cas où T_db est inconnu, mais h et RH sont fournis
    if T_db is None and h is not None and RH is not None:
        tolerance = 0.1

        # Fonction à résoudre : écart entre l'enthalpie calculée et l'enthalpie fournie
        def equation(T_db):
            # Calcul de la pression de vapeur saturée Pv_sat à T_db
            Pv_sat = Air_Pv_sat(T_db)

            # Calcul de l'humidité absolue w à partir de RH et T_db
            Pv = Pv_sat * (RH / 100)
            w = 0.62198 * Pv / (P - Pv) * 1000

            # Calcul de l'enthalpie à partir de w et T_db
            h_calc = 1.006 * T_db + (w * (2501 + 1.86 * T_db)) / 1000

            # Retourne l'écart entre l'enthalpie calculée et l'enthalpie fournie
            return h_calc - h
        
        # Estimation initiale pour T_db (on peut commencer avec 20°C)
        T_db_initial_guess = 20
        
        # Utilisation de fsolve pour résoudre l'équation
        T_db_solution = fsolve(equation, T_db_initial_guess, xtol=tolerance)

        # fsolve retourne un tableau, donc il faut accéder à la première valeur
        T_db_solution = T_db_solution[0]

        # Calcul de l'humidité absolue correspondante
        Pv_sat = Air_Pv_sat(T_db_solution)
        Pv = Pv_sat * (RH / 100)
        w = 0.62198 * Pv / (P - Pv) * 1000
        ################""
    if w is not None:
        w=round(w,3)
    return w


# def Air_h(T_db=None, w=None, T_wb=None):
# 	if (T_db is not None and w is not None) :
# 		Enthalpie = 1.006 * T_db + (w / 1000) * (2501 + 1.86 * T_db)
#     elif (T_db is not None and T_wb is not None) :
# 		w=Air_w(T_db=T_db, T_wb=T_wb)
# 		Enthalpie = 1.006 * T_db + (w / 1000) * (2501 + 1.86 * T_db)
# 	else:
# 		Enthalpie=None
# 	return Enthalpie
#: Methodes de `Air_T_wb`. Defaut : l'eq. (31) d'ASHRAE (2026-11-09).
WET_BULB_METHODS = ("ashrae_eq31", "legacy_isenthalpic")


def wet_bulb_citation():
    """Source de `Air_T_wb` (methode par defaut) -- import paresseux, voir
    `source_citation`."""
    from ThermodynamicCycles.References import cite
    return cite('ashrae_fundamentals_2021', chapter=1, page='1.10',
                note="eq. (31) definition de t*, eq. (30) h, eq. (32) hw* = "
                     "4,186 t*, eq. (34) hw* = -333,4 + 2,1 t* sous 0 C")


def _water_enthalpy_at(t_star):
    """hw* (kJ/kg) de l'eau d'appoint a t* : eq. (32) au-dessus de 0 C,
    eq. (34) (glace) en dessous -- ASHRAE Fundamentals 2021, ch.1 p.1.10."""
    return 4.186 * t_star if t_star >= 0.0 else -333.4 + 2.1 * t_star


def Air_T_wb(T_db=None, RH=None, P=101325.0, w=None, h=None, method="ashrae_eq31"):
    """Temperature thermodynamique de bulbe humide t* (C), arrondie a 0,01 K.

    ``method="ashrae_eq31"`` (defaut depuis le 2026-11-09) : resout l'eq. (31)
    d'ASHRAE Fundamentals 2021 ch.1 p.1.10, h + (Ws* - W).hw* = hs*, avec h
    par l'eq. (30) et hw* par l'eq. (32) / (34). C'est la DEFINITION de t*.

    ``method="legacy_isenthalpic"`` : ancienne resolution a enthalpie
    constante h(t, W) = h(t*, Ws*), qui oublie l'enthalpie de l'eau
    d'appoint. Conservee bit a bit ; elle sous-estime t* de 0,02 K (10 C) a
    0,36 K (80 C), ecart mesure par `test/AHU/test_air_humide_ashrae.py`.
    """
    if method not in WET_BULB_METHODS:
        raise ValueError("Air_T_wb : methode %r inconnue, attendu l'une de %s"
                         % (method, WET_BULB_METHODS))
    if (w is not None and h is not None):
        T_db = Air_T_db(w=w, h=h)

    # Humidité absolue à T_db et RH
    if w is None:
        w = Air_w(RH=RH, P=P, T_db=T_db)

    if method == "legacy_isenthalpic":
        # Fonction à résoudre pour trouver T_wb
        def equation(T_wb):
            w_wb = Air_w(RH=100, P=P, T_db=T_wb)  # Humidité absolue à saturation à T_wb
            h = 1.006 * T_db + (w / 1000) * (2501 + 1.86 * T_db)  # Enthalpie à T_db
            h_wb = 1.006 * T_wb + (w_wb / 1000) * (2501 + 1.86 * T_wb)  # Enthalpie à T_wb
            return h - h_wb

        T_wb_initial_guess = T_db - 5  # Devine initiale pour la résolution
        T_wb_solution = fsolve(equation, T_wb_initial_guess)[0]
        return round(T_wb_solution, 2)

    from scipy.optimize import brentq
    W = w / 1000.0
    h_air = 1.006 * T_db + W * (2501 + 1.86 * T_db)            # eq. (30)

    def eq31(t_star):
        Ws = Air_w(RH=100, P=P, T_db=t_star) / 1000.0
        hs = 1.006 * t_star + Ws * (2501 + 1.86 * t_star)     # eq. (30) a saturation
        return h_air + (Ws - W) * _water_enthalpy_at(t_star) - hs

    # f(T_db) = (Ws - W)(hw* - hg) <= 0 ; f(-60 C) > 0 tant que W > Ws(-60 C).
    t_low = -60.0
    if eq31(t_low) <= 0.0:
        raise ValueError("Air_T_wb : t* sous -60 C (W = %.3g g/kg a %.1f C), hors "
                         "du domaine traite" % (w, T_db))
    if Air_Pv_sat(T_db) >= P:
        # Air plus chaud que l'ebullition : la saturation n'existe pas a T_db, t* est
        # cherchee sous la temperature ou Pv_sat = 0,999 P.
        t_high = brentq(lambda t: Air_Pv_sat(t) - 0.999 * P, t_low, T_db, xtol=1e-6)
        if eq31(t_high) >= 0.0:
            raise ValueError("Air_T_wb : t* trop proche de l'ebullition (W = %.3g g/kg a %.1f C), hors "
                             "du domaine traite" % (w, T_db))
        return round(brentq(eq31, t_low, t_high, xtol=1e-6), 2)
    if eq31(T_db) >= 0.0:
        return round(T_db, 2)          # sature (ou sursature) : t* = t
    return round(brentq(eq31, t_low, T_db, xtol=1e-6), 2)



def Air_h(T_db=None, w=None, T_wb=None, RH=None):
    # Si T_db et w sont fournis
    if RH is not None:
        w=Air_w(T_db=T_db,RH=RH)
    
    # Si T_db et T_wb sont fournis
    if T_wb is not None:
        w = Air_w(T_db=T_db, T_wb=T_wb)  
       
    if T_db is not None and w is not None:
        Enthalpie = 1.006 * T_db + (w / 1000) * (2501 + 1.86 * T_db)
    
    # Si aucune des conditions précédentes n'est remplie
    else:
        Enthalpie = None
    
    return round(Enthalpie,3)


     


# 	return rho_hum
def Air_rho_dry(T_db=None, RH=None, P=101325, T_wb=None,w=None,h=None):
    if (T_db is not None and w is not None) or (h is not None and w is not None):
        rho_dry=Air_rho_hum(T_db=T_db,w=w,h=h)/(1+w/1000)
    if (T_db is not None and RH is not None) or (T_db is not None and T_wb is not None):
        rho_dry=Air_rho_hum(T_db=T_db,RH=RH,T_wb=T_wb,)/(1+Air_w(RH=RH,T_db=T_db,T_wb=T_wb,)/1000)
    return rho_dry

def Air_v_dry(T_db=None, RH=None, P=101325, T_wb=None,w=None,h=None):
    v_dry=1/Air_rho_dry(T_db=T_db, RH=RH, P=P, T_wb=T_wb,w=w,h=h)
    return v_dry

#: Constantes des gaz parfaits de l'air sec et de la vapeur d'eau (J/(kg·K)).
#: ASHRAE Handbook — Fundamentals 2021 (SI), ch. 1 « Psychrometrics », éq. (28) p. 1.10 :
#: v = 0,287 042 (t + 273,15)(1 + 1,607 858 W)/p, soit R_da = 287,042 et
#: R_w = 287,042 × 1,607 858 = 461,523.
R_AIR_SEC_ASHRAE = 287.042
R_VAPEUR_ASHRAE = 461.523
#: Constantes historiques de la bibliothèque (sans source), conservées en option.
R_AIR_SEC_HISTORIQUE = 287.66
R_VAPEUR_HISTORIQUE = 461.0


def gas_constants_citation():
    """Source de R_AIR_SEC_ASHRAE / R_VAPEUR_ASHRAE -- import paresseux, voir
    `source_citation`."""
    from ThermodynamicCycles.References import cite
    return cite('ashrae_fundamentals_2021', chapter=1, page='1.10',
                note="eq. (28) v = 0,287 042 (t + 273,15)(1 + 1,607 858 W)/p")


def Air_rho_hum(T_db=None, RH=None, P=101325, T_wb=None,w=None,h=None, constantes_gaz="ASHRAE"):
    """Masse volumique de l'air humide (kg d'air humide / m³), mélange de gaz parfaits.

    constantes_gaz : "ASHRAE" (défaut, éq. (28) p. 1.10 de l'ASHRAE Fundamentals 2021)
    ou "historique" (Ra = 287,66, Rv = 461 : ancien calcul, +0,22 % sur le volume
    spécifique, gardé pour rejouer d'anciens résultats).

    VALIDATION : test/AHU/test_air_rho_hum_ashrae_2021.py — ASHRAE Fundamentals 2021,
    ch. 1, exemple 1 p. 1.12 (40 °C sec, 20 °C humide) : v = 0,896 m³/kg air sec publié.
    """
    if (w is not None and h is not None):
        T_db=Air_T_db(w=w,h=h)
        RH=Air_RH(w=w,h=h)
    if RH is None and T_wb is not None:
        RH = Air_RH(T_db=T_db, T_wb=T_wb)  # Calculer RH si T_wb est fourni
    
    if (T_db is not None and RH is None and w is not None):
        RH=Air_RH(T_db=T_db, w=w)
    
    Tk = T_db + 273.15  # Conversion en Kelvin
    if constantes_gaz == "ASHRAE":
        Rv, Ra = R_VAPEUR_ASHRAE, R_AIR_SEC_ASHRAE
    elif constantes_gaz == "historique":
        Rv, Ra = R_VAPEUR_HISTORIQUE, R_AIR_SEC_HISTORIQUE
    else:
        raise ValueError("constantes_gaz doit valoir 'ASHRAE' ou 'historique'")
    Psat = Air_Pv_sat(T_db)  # Pression de vapeur saturée à T_db
    
    # Pression partielle de vapeur d'eau
    Pv = Psat * (RH / 100)
    
    # Masse volumique des constituants
    rho_v = Pv / (Rv * Tk)  # Masse volumique de la vapeur d'eau
    rho_a = (P - Pv) / (Ra * Tk)  # Masse volumique de l'air sec
    
    # Calcul de la constante des gaz pour l'air humide
    Rah = Ra / (1 - ((RH / 100) * Psat / P) * (1 - Ra / Rv))
    
    # Masse volumique de l'air humide
    #rho_hum=(P/(Rah*Tk))
    #print('rho_hum 1',rho_hum)
    #rho_hum=(1-((1-Ra/Rv)*Pv)/P)*P/(Ra*Tk)
    #print('rho_hum 2',rho_hum)
    rho_hum = (rho_a * Ra + rho_v * Rv) / Rah
    #print('rho_hum 3',rho_hum)
    
    return rho_hum



def Air_v_hum(T_db=None, RH=None, P=101325,T_wb=None,w=None,h=None):
    rho_hum=Air_rho_hum(T_db=T_db, RH=RH, P=P,T_wb=T_wb,w=w,h=h)
    v_hum=1/rho_hum
    return v_hum





from scipy.optimize import fsolve
from math import exp, log

def Air_T_db(RH=None, w=None, h=None, Pv_sat=None, P=101325):
    if RH is not None and w is not None:
        # Calcul de T_db à partir de RH et w
        def equations(T_db):
            Pv_sat_calculated = Air_Pv_sat(T_db)
            Pv = P * (w / 1000) / (0.62198 + w / 1000)
            return Pv_sat_calculated * RH / 100 - Pv

        T_db_initial_guess = 20.0
        T_db_solution = fsolve(equations, T_db_initial_guess)
        return round(T_db_solution[0],3)

    elif h is not None and w is not None:
        # Calcul de T_db à partir de h et w
        T_db_solution=(h - (w / 1000) * 2501) / (1.006 + (w / 1000) * 1.86)
        return round(T_db_solution,2)

    elif Pv_sat is not None:
        # Calcul de T_db à partir de Pv_sat
        def inverse_Pv_sat(T_db):
            return Air_Pv_sat(T_db) - Pv_sat

        T_db_initial_guess = 20.0
        T_db_solution = fsolve(inverse_Pv_sat, T_db_initial_guess)[0]
        return round(T_db_solution,3)

    else:
        raise ValueError("Insufficient parameters provided for T_db calculation")


##################""

def Air_T_wb_ROLAND_STULL(Td, RH) :   #calcul de la temp du bulbe humide
	Tw = Td * atan(0.151977 * (RH + 8.313659) ** (1 / 2)) + atan(Td + RH) - atan(RH - 1.676331) + 0.00391838 * (RH) ** (3 / 2) * atan(0.023101 * RH) - 4.686035
#Tw = 20 * atan(0.151977 * (50 + 8.313659) ** (1 / 2)) + atan(20 + 50) - atan(50 - 1.676331) + 0.00391838 * (50) ** (3 / 2) * atan(0.023101 * 50) - 4.686035
	return round(Tw,3)

#Wet-Bulb Temperature from Relative Humidity and Air Temperature
#ROLAND STULL
#University of British Columbia, Vancouver, British Columbia, Canada
#(Manuscript received 14 July 2011, in final form 28 August 2011)


# def w(Pv_sat, RH, P):



# 	Pv = Pv_sat * (RH / 100)
# 	w= 0.62198 * Pv / (P - Pv) * 1000


# 	return w








def T_sat(w_target):

	"""Temperature (degC) ou l'air sature contient w_target (g/kg), a 0,02 K pres, sous 101 325 Pa."""
	if not w_target > 0:
		raise ValueError("T_sat : humidite absolue w_target = %r g/kg, valeur positive attendue" % (w_target,))
	T = -100
	Erreur = Air_w(Pv_sat=Air_Pv_sat(T), RH=100) - w_target


	while Erreur <= 0 :
		T = T + 0.02
		Erreur = Air_w(Pv_sat=Air_Pv_sat(T), RH=100) - w_target



	T_sat = T

	return T_sat





from scipy.optimize import fsolve

def Air_T_dp(w=None, P=101325,T_wb=None, T_db=None, RH=None, h=None):
    """
    Calcule la température de rosée en fonction de w_target (rapport d'humidité) et P (pression atmosphérique).
    """


    if (w is None and T_wb is not None and T_db is not None):
        w=Air_w(T_wb=T_wb, T_db=T_db)
    
    if (w is None and RH is not None and T_db is not None):
        w=Air_w(RH=RH, T_db=T_db)

    if (w is None and h is not None and T_db is not None):
        w=Air_w(h=h, T_db=T_db)
    
    if (w is None and h is not None):
        w=Air_w(h=h, RH=100)
    

    # Fonction d'erreur pour trouver T où Pv_sat(T) correspond à w
    def error_function(T):
        Pv_sat = Air_Pv_sat(T)
        w_calc = 0.62198 * Pv_sat / (P - Pv_sat) * 1000
        return w_calc - w

    # Résolution avec une estimation initiale
    T_initial_guess = 10.0  # Vous pouvez ajuster cela selon les besoins
    T_rosee_solution = fsolve(error_function, T_initial_guess)

    return round(T_rosee_solution[0],2)








