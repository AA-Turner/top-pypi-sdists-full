"""CurvedBend -- coude courbe (Idel'chik, Diagramme 6.1).

Perte de charge dans un coude courbe = singularite (deviation) + frottement le
long de la longueur developpee.

SOURCE PRIMAIRE (correlation 'idelchik', DEFAUT depuis 2026-09)
----------------------------------------------------------------
I. E. Idel'chik, *Handbook of Hydraulic Resistance*, 4e ed. revue et
augmentee, Begell House, 2008, DIAGRAMME 6.1, p.424-426 (exemplaire detenu,
`bibliographie/`). Coudes a R0/D0 < 3, 0 < delta <= 180 deg, l0/Dh >= 10.

    zeta = zeta_loc + zeta_fr
    zeta_loc = A1 . B1 . C1                         (parois lisses, Re >= 2e5)
    zeta_loc = k_Delta . k_Re . A1 . B1 . C1        (parois rugueuses, Re >= 1e4)
    zeta_fr  = 0.0175 . delta_deg . lambda . R0/Dh  (= lambda . L_dev / Dh)

    A1 (angle)        : delta <= 70 deg : 0.9 sin(delta)
                        delta  = 90 deg : 1.0
                        delta >= 100 deg: 0.7 + 0.35 delta/90
                        (entre 70 et 100 deg : interpolation lineaire entre
                        les deux formules -- la source ne donne que la table)
    B1 (courbure)     : 0.5 <= R0/D0 <= 1.0 : 0.21 (R0/D0)^-2.5
                        R0/D0 >= 1.0        : 0.21 (R0/D0)^-0.5
    C1 (section)      : 1.0 pour une section circulaire ou carree ;
                        table a0/b0 pour une section rectangulaire.
    k_Re (Reynolds)   : R0/D0 0.50-0.55 : 1 + 4400/Re
                        R0/D0 0.55-0.70 : 5.45 / Re^0.131
                        R0/D0 > 0.70    : 1.3 - 0.29 ln(Re . 1e-5)
                        (formules << tentatives >> de la source ; k_Re = 1 des
                        que Re >= 2e5, la table du diagramme y tend)
    k_Delta (rugosite): table du diagramme (p.425), voir `idelchik_k_roughness`.

REGIME 3 : 3.10^3 < Re < 10^4 (ajoute en 2026-09, item 8 de la file)
--------------------------------------------------------------------
La source ne prolonge PAS k_Re en dessous de 10^4 : elle change de forme.
Point 3) du diagramme, p.424, imprime tel quel :

    zeta = A2/Re + zeta_qu + zeta_fr

ou zeta_qu est zeta_loc pris a Re > 2.10^5 -- donc A1.B1.C1 SANS k_Re ni
k_Delta -- et A2 se lit dans la table de la p.424, indexee par R0/D0 (ou par
r0/D0 pour les coudes a angle arrondi des Diagrammes 6.7 a 6.9, qui renvoient
a cette meme table) :

    R0/D0 (r0/D0)   0-0.05  >0.05-0.20  >0.2-0.5  >0.5-1.5  >1.5-2.0
    A2 x 10^-3        4.0       6.0      4.0-2.0     1.0       0.6

Trois choses que la source dit, et qu'il faut redire :
  * elle qualifie A2 de << tentatively >> -- c'est un ordre de grandeur ;
  * la cellule >0.2-0.5 publie un INTERVALLE (4000 a 2000), pas un nombre :
    `idelchik_A2` l'interpole lineairement ET rend l'intervalle publie, pour
    que l'incertitude reste lisible (`A2_interval` du dict resultat) ;
  * la table S'ARRETE a R0/D0 = 2.0 alors que le diagramme va jusqu'a 3.0.
    Au-dela, RIEN n'est publie : `OutOfTableError` est levee plutot qu'une
    extrapolation muette (invariant n.2 du depot).

Les deux formes NE SE RACCORDENT PAS a Re = 10^4 : a R0/D0 = 1.5, k_Re rend
zeta_loc = 0.337 juste au-dessus, la forme A2/Re rend 0.272 juste en dessous
-- un saut de -19 %. C'est un ecart de la source, pas du code ; il est mesure
par le test `test_les_deux_formes_ne_se_raccordent_pas_a_1e4`.

En dessous de 3.10^3, la source ne publie plus rien du tout pour les coudes :
`out_of_domain` est leve et `k_Re` reste borne a sa valeur en 3.10^3.

⚠️ CE QUE LA CORRELATION HISTORIQUE ('legacy') FAISAIT DE FAUX
-----------------------------------------------------------------
    ksi_loc = 0.21 / (R0/d)^2.5 * (delta/90)

  1. La branche R0/D0 >= 1 etait ABSENTE : la loi en (R0/D0)^-2.5 etait
     appliquee partout. A R0/D0 = 1.5 (coude standard « 1.5 D ») elle rend
     0.076 la ou Idel'chik imprime 0.17 : -55 %. A R0/D0 = 2 : 0.037 contre
     0.15, -75 %. C'est la plage la PLUS COURANTE des coudes de chauffage.
  2. Le facteur d'angle etait LINEAIRE (delta/90). A 45 deg il rend 0.50 la
     ou Idel'chik donne 0.9 sin 45 = 0.64 (-21 %) ; a 180 deg il rend 2.0
     contre 1.40 (+43 %).
  3. Aucune correction de Reynolds ni de rugosite.

La correlation 'legacy' reste disponible bit a bit pour reproduire les
resultats anterieurs : `bend.correlation = 'legacy'`.

Convention Python :
    Inlet  -> port amont (I)
    Outlet -> port aval  (O)
    Parametres : d_hyd, R_0, delta (rad), K (rugosite m), correlation
"""

import math
import pandas as pd
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.Hydraulic.HandbookCorrections import handbook_local_multiplier
from ThermodynamicCycles.results_frame import finalize_df, stamp
from ThermodynamicCycles.recalcul import oublier, publier


SOURCE = ("I. E. Idel'chik, Handbook of Hydraulic Resistance, 4th ed., "
          "Begell House, 2008, Diagram 6.1, pp. 424-426")

CORRELATIONS = ('idelchik', 'legacy')

#: Table A1 = f(delta) imprimee p.425 (graph a), pour les tests de recoupement.
A1_TABLE = ((0, 0.0), (20, 0.31), (30, 0.45), (45, 0.60), (60, 0.78),
            (75, 0.90), (90, 1.00), (110, 1.13), (130, 1.20), (150, 1.28),
            (180, 1.40))

#: Table B1 = f(R0/D0) imprimee p.425 (graphs b, c), pour les tests.
B1_TABLE = ((0.5, 1.18), (0.6, 0.77), (0.7, 0.51), (0.8, 0.37), (0.9, 0.28),
            (1.0, 0.21), (1.25, 0.19), (1.5, 0.17), (2.0, 0.15), (3.0, 0.11))

#: Table C1 = f(a0/b0) p.425 (graph d) -- section rectangulaire.
C1_TABLE = ((0.25, 1.30), (0.50, 1.17), (0.75, 1.09), (1.0, 1.00),
            (1.5, 0.90), (2.0, 0.85), (3.0, 0.85), (4.0, 0.90), (5.0, 0.95),
            (6.0, 0.98), (7.0, 1.00), (8.0, 1.00))

#: Bornes du regime 3 (point 3 du Diagramme 6.1, p.424).
RE_REGIME3_MIN = 3.0e3
RE_REGIME3_MAX = 1.0e4

#: Table A2 de la p.424, TELLE QU'IMPRIMEE : (borne sup. de R0/D0, A2 a gauche
#: de la cellule, A2 a droite de la cellule), A2 en unites de 10^3.
#: Une seule cellule publie un intervalle (>0.2-0.5 : 4.0 a 2.0) ; les autres
#: publient un nombre unique, donc gauche = droite.
A2_TABLE = ((0.05, 4.0, 4.0),
            (0.20, 6.0, 6.0),
            (0.50, 4.0, 2.0),
            (1.50, 1.0, 1.0),
            (2.00, 0.6, 0.6))

#: Au-dela de cette valeur, la table A2 ne publie plus rien.
A2_R_OVER_D_MAX = 2.0


class OutOfTableError(ValueError):
    """Lecture demandee hors de la table publiee -- aucune valeur n'existe.

    Le depot refuse d'extrapoler une table : une valeur inventee serait
    indiscernable d'une valeur lue (invariant n.2).
    """


def _interp(table, x):
    xs = [p[0] for p in table]
    ys = [p[1] for p in table]
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(1, len(xs)):
        if x <= xs[i]:
            t = (x - xs[i - 1]) / (xs[i] - xs[i - 1])
            return ys[i - 1] + t * (ys[i] - ys[i - 1])
    return ys[-1]


def idelchik_A1(delta_deg):
    """Facteur d'angle A1, Diagramme 6.1 (formules << tentatives >> p.424)."""
    d = float(delta_deg)
    if d < 0:
        raise ValueError("delta doit etre >= 0, recu %r deg" % (d,))
    if d <= 70.0:
        return 0.9 * math.sin(math.radians(d))
    if d >= 100.0:
        return 0.7 + 0.35 * d / 90.0
    # 70 < delta < 100 : la source ne donne que la table (graph a) : 0.90 a
    # 75 deg, 1.00 a 90 deg. Interpolation lineaire par les points de la table,
    # raccordee aux deux formules en 70 et 100 deg.
    pts = ((70.0, 0.9 * math.sin(math.radians(70.0))), (75.0, 0.90),
           (90.0, 1.00), (100.0, 0.7 + 0.35 * 100.0 / 90.0))
    return _interp(pts, d)


def idelchik_B1(r_over_d):
    """Facteur de courbure B1, Diagramme 6.1 (formules p.424).

    Domaine du diagramme : 0.5 <= R0/D0 < 3. En dessous de 0.5 la formule est
    appliquee telle quelle (elle croit vite) ; au-dela de 3 c'est le Diagramme
    6.2 (serpentins) qui s'applique -- le drapeau `out_of_domain` de
    `zeta_curved_bend` le signale, la valeur n'est pas bornee.
    """
    r = float(r_over_d)
    if r <= 0:
        raise ValueError("R0/D0 doit etre > 0, recu %r" % (r,))
    if r < 1.0:
        return 0.21 * r ** (-2.5)
    return 0.21 * r ** (-0.5)


def idelchik_C1(aspect_ratio=None):
    """Facteur de section C1 : 1.0 (circulaire/carree) ou table a0/b0."""
    if aspect_ratio is None:
        return 1.0
    return _interp(C1_TABLE, float(aspect_ratio))


def idelchik_kRe(Re, r_over_d):
    """Correction de Reynolds k_Re (Diagramme 6.1, formules p.424).

    Vaut 1 pour Re >= 2e5 (regime auto-modele). En dessous de 3e3 la source
    passe a la forme A2/Re + zeta_qu (non implementee) : on borne k_Re a la
    valeur a 3e3 et on signale par `out_of_domain` dans l'appelant.
    """
    if Re is None or Re <= 0:
        return 1.0
    Re = max(float(Re), 3.0e3)
    if Re >= 2.0e5:
        return 1.0
    r = float(r_over_d)
    if r <= 0.55:
        k = 1.0 + 4400.0 / Re
    elif r <= 0.70:
        k = 5.45 / Re ** 0.131
    else:
        k = 1.3 - 0.29 * math.log(Re * 1.0e-5)
    return max(1.0, k)


def idelchik_A2(r_over_d):
    """Coefficient A2 du regime 3.10^3 < Re < 10^4 (Diagramme 6.1, table p.424).

    Rend `(A2, (A2_min_publie, A2_max_publie))`. Les deux bornes different pour
    la seule cellule que la source publie sous forme d'intervalle (0.2 < R0/D0
    <= 0.5 : de 4000 a 2000) ; `A2` y est l'interpolation lineaire dans la
    cellule -- une LECTURE de l'intervalle, que la source n'impose pas.

    Leve `OutOfTableError` au-dela de R0/D0 = 2.0 : la table s'arrete la.
    """
    r = float(r_over_d)
    if r <= 0:
        raise ValueError("R0/D0 doit etre > 0, recu %r" % (r,))
    if r > A2_R_OVER_D_MAX * (1.0 + 1.0e-12):
        raise OutOfTableError(
            "Coude a R0/D0 = %.2f en regime 3e3 < Re < 1e4 : la table A2 du "
            "Diagramme 6.1 (p.424) s'arrete a R0/D0 = %.1f et rien n'est "
            "publie au-dela. Aucune valeur n'est extrapolee. Pour R0/D0 >= 3 "
            "c'est le Diagramme 6.2 (serpentins) qui s'applique ; sinon, "
            "poser apply_reynolds_factor = False pour n'obtenir que "
            "zeta_qu + zeta_fr, en connaissance de cause."
            % (r, A2_R_OVER_D_MAX))
    borne_basse = 0.0
    for borne_haute, gauche, droite in A2_TABLE:
        # Tolerance relative sur la borne : R0/D0 se calcule le plus souvent
        # comme R_0 / d_hyd, et 1.5 * 0.05 / 0.05 rend 1.5000000000000002.
        # Sans elle, un coude 1.5 D bascule dans la cellule suivante (A2 = 600
        # au lieu de 1000) pour une erreur d'arrondi -- la cellule ">0.5-1.5"
        # inclut 1.5, c'est la source qui le dit.
        if r <= borne_haute * (1.0 + 1.0e-12):
            if gauche == droite:
                valeur = gauche
            else:
                t = (r - borne_basse) / (borne_haute - borne_basse)
                valeur = gauche + t * (droite - gauche)
            return valeur * 1.0e3, (min(gauche, droite) * 1.0e3,
                                    max(gauche, droite) * 1.0e3)
        borne_basse = borne_haute
    raise OutOfTableError("R0/D0 = %.2f hors table A2" % r)   # inatteignable


def _swamee_jain(Re, k_d):
    if Re < 2300:
        return 64.0 / max(Re, 1.0)
    return 0.25 / (math.log10(k_d / 3.7 + 5.74 / Re ** 0.9)) ** 2


def idelchik_k_roughness(Re, rel_roughness, r_over_d):
    """Correction de rugosite k_Delta -- table << Values of k_Delta >> p.425.

    Lecture de la table (deux groupes de colonnes selon R0/D0) :

        R0/D0 0.5-0.55 | Re 3e3-4e4 | Re > 4e4
          Delta = 0          1.0        1.0
          0 < Delta <= 1e-3  1.0        1 + 0.5e3 Delta
          Delta > 1e-3       1.0        ~1.5

        R0/D0 > 0.55   | Re 3e3-4e4 | 4e4 < Re <= 2e5 | Re > 2e5
          Delta = 0          1.0        1.0               1.0
          0 < Delta <= 1e-3  1.0        lambda_D/lambda_sm  1 + 1e3 Delta
          Delta > 1e-3       1.0        ~2.0              ~2.0

    lambda_D/lambda_sm est le rapport des coefficients de frottement rugueux
    et lisse au meme Re (Diagrammes 2.2-2.6), calcule ici par Swamee-Jain.
    Les valeurs << ~1.5 >> et << ~2.0 >> sont imprimees avec un tilde par la
    source : ce sont des ordres de grandeur, pas des mesures.
    """
    d = float(rel_roughness or 0.0)
    if d <= 0.0 or Re is None or Re <= 4.0e4:
        return 1.0
    r = float(r_over_d)
    if r <= 0.55:
        if d <= 1.0e-3:
            return 1.0 + 0.5e3 * d
        return 1.5
    if d <= 1.0e-3:
        if Re <= 2.0e5:
            return max(1.0, _swamee_jain(Re, d) / _swamee_jain(Re, 0.0))
        return 1.0 + 1.0e3 * d
    return 2.0


def zeta_curved_bend(delta_rad, r_over_d, Re, lambda_fri, rel_roughness=0.0,
                     aspect_ratio=None, correlation='idelchik',
                     apply_reynolds_factor=True, apply_roughness_factor=True):
    """Coefficient de perte TOTAL d'un coude courbe, rapporte a rho.V^2/2.

    Rend un dict : ksi_loc, ksi_fr, ksi_total, A1, B1, C1, kRe, kD, A2,
    A2_interval, regime, out_of_domain (bool), domain_note (str).

    `regime` nomme la forme du Diagramme 6.1 effectivement appliquee :
    'auto-modele' (Re >= 2.10^5, k_Re = 1), 'kRe' (point 2, Re >= 10^4) ou
    'A2/Re' (point 3, 3.10^3 < Re < 10^4). Il vaut 'legacy' pour la
    correlation historique.
    """
    if correlation not in CORRELATIONS:
        raise ValueError("correlation inconnue %r ; attendu %s"
                         % (correlation, " | ".join(CORRELATIONS)))
    delta_deg = math.degrees(float(delta_rad))
    r = float(r_over_d)
    ksi_fr = float(lambda_fri) * float(delta_rad) * r     # lambda . L_dev / D
    notes = []

    if correlation == 'legacy':
        f_delta = delta_deg / 90.0
        ksi_loc = (0.21 / r ** 2.5 * f_delta) if r > 0 else 1.19 * f_delta
        return dict(ksi_loc=ksi_loc, ksi_fr=ksi_fr, ksi_total=ksi_loc + ksi_fr,
                    A1=None, B1=None, C1=None, kRe=1.0, kD=1.0,
                    A2=None, A2_interval=None, regime='legacy',
                    out_of_domain=False, domain_note='')

    A1 = idelchik_A1(delta_deg)
    B1 = idelchik_B1(r)
    C1 = idelchik_C1(aspect_ratio)
    #: zeta_qu = zeta_loc pris a Re > 2.10^5 : parois lisses, sans k_Re ni
    #: k_Delta. C'est la definition que le point 3 du diagramme en donne.
    ksi_qu = A1 * B1 * C1

    en_regime3 = (apply_reynolds_factor and Re is not None
                  and RE_REGIME3_MIN < float(Re) < RE_REGIME3_MAX)
    A2 = A2_interval = None
    remarques = []
    if en_regime3:
        # Point 3, p.424 : zeta = A2/Re + zeta_qu + zeta_fr. Aucune des deux
        # corrections multiplicatives n'intervient dans cette forme.
        A2, A2_interval = idelchik_A2(r)
        kRe = kD = 1.0
        ksi_loc = A2 / float(Re) + ksi_qu
        regime = 'A2/Re'
        remarques.append(
            "Re = %.0f dans 3e3-1e4 : forme A2/Re + zeta_qu (point 3 du "
            "Diagramme 6.1, p.424), A2 = %.0f donne << tentatively >> par la "
            "source" % (Re, A2))
        if A2_interval[0] != A2_interval[1]:
            remarques.append(
                "la cellule R0/D0 de la table A2 publie un INTERVALLE "
                "(%.0f a %.0f) : A2 = %.0f en est une interpolation lineaire"
                % (A2_interval[0], A2_interval[1], A2))
    else:
        kRe = idelchik_kRe(Re, r) if apply_reynolds_factor else 1.0
        kD = (idelchik_k_roughness(Re, rel_roughness, r)
              if apply_roughness_factor else 1.0)
        ksi_loc = kRe * kD * ksi_qu
        regime = ('auto-modele' if (Re is None or float(Re) >= 2.0e5)
                  else 'kRe')

    if r < 0.5 or r >= 3.0:
        notes.append("R0/D0 = %.2f hors du domaine 0.5 <= R0/D0 < 3 du "
                     "Diagramme 6.1 (au-dela de 3 : Diagramme 6.2, modele "
                     "Hydraulic.Coil)" % r)
    if Re is not None and 0 < float(Re) <= RE_REGIME3_MIN:
        notes.append("Re = %.0f <= 3e3 : la source ne publie aucune forme "
                     "sous cette borne pour les coudes ; k_Re reste borne a "
                     "sa valeur en 3e3" % Re)
    if delta_deg > 180.0:
        notes.append("delta = %.0f deg > 180 deg" % delta_deg)
    return dict(ksi_loc=ksi_loc, ksi_fr=ksi_fr, ksi_total=ksi_loc + ksi_fr,
                A1=A1, B1=B1, C1=C1, kRe=kRe, kD=kD,
                A2=A2, A2_interval=A2_interval, regime=regime,
                out_of_domain=bool(notes),
                domain_note="; ".join(notes + remarques))


class Object(TwoPortPressureMixin):
    INTERFACE = {
        'titre': 'Coude cintré', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'd_hyd', 'l': 'Diamètre hydraulique', 'u': 'm', 'defaut': 0.04}, {'k': 'R_0', 'l': 'Rayon de courbure (défaut 0,5 × d)', 'u': 'm', 'defaut': None}, {'k': 'delta', 'l': 'Angle du coude', 'u': 'rad', 'defaut': None}, {'k': 'K', 'l': 'Rugosité absolue', 'u': 'm', 'defaut': 1.5e-06}], 'choix': [{'k': 'correlation', 'l': 'Corrélation', 'options': ['idelchik', 'legacy'], 'defaut': 'idelchik'}], 'resultats': [{'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'}, {'k': 'V', 'l': 'Vitesse', 'u': 'm/s'}, {'k': 'Re', 'l': 'Nombre de Reynolds', 'u': ''}, {'k': 'ksi_loc', 'l': 'Coefficient de perte singulière', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None

        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        # Parametres
        self.d_hyd = 0.04                # m
        self.R_0 = None                  # m -- rayon de courbure (defaut : 0.5*d_hyd)
        self.delta = math.pi / 2         # rad -- angle (defaut 90°)
        self.K = 0.0015e-3               # m -- rugosite
        self.aspect_ratio = None         # a0/b0, section rectangulaire (None = circulaire)

        # 'idelchik' (Diagramme 6.1, defaut) ou 'legacy' (formule historique).
        self.correlation = 'idelchik'
        self.apply_reynolds_factor = True    # k_Re (Re < 2e5)
        self.apply_roughness_factor = True   # k_Delta

        # Sorties
        self.rho = None
        self.eta = None
        self.A = None
        self.V = None
        self.Re = None
        self.ksi_loc = None              # coefficient singularite
        self.ksi_loc_base = None
        self.ksi_fr = None
        self.lambda_FRI = None
        self.A1 = None
        self.B1 = None
        self.C1 = None
        self.kRe = None
        self.kD = None
        self.A2 = None                   # regime 3e3 < Re < 1e4 seulement
        self.regime = None               # 'auto-modele' | 'kRe' | 'A2/Re'
        self.out_of_domain = False
        self.domain_note = ''
        self.delta_P = None              # Pa
        self.df = []

        # Ajustements optionnels inspirés du handbook Idelchik.
        self.apply_handbook_corrections = False
        self.handbook_roughness_multiplier = None
        self.handbook_aspect_ratio = None

        # Propagation de pression backend (callback Outlet/Inlet -> recalcul).
        self._wire_pressure_callbacks()

    @staticmethod
    def _friction_factor(Re, k_d):
        """Colebrook-White explicit (Swamee-Jain)."""
        return _swamee_jain(Re, k_d)

    def calculate(self):
        stamp(self)  # horodatage commun (results_frame)
        # Fluid_connect peut lancer un premier calcul avant que d_hyd soit donne :
        # le rayon par defaut doit suivre d_hyd (VB61, DN100 : 512,6 Pa pour 52,4).
        oublier(self)
        if self.R_0 is None:
            publier(self, 'R_0', 0.5 * self.d_hyd)

        fluid = self.Inlet.fluid
        # Pression connue pour l'etat/rho : Inlet.P sinon Outlet.P (on peut remonter
        # depuis l'aval). Pour un liquide, rho ~ independant de P.
        P = self._pressure_ref()
        h = self.Inlet.h
        m = self.Inlet.F if self.Inlet.F is not None else 0.0

        self.rho = ThermoPropsSI('D', 'P', P, 'H', h, fluid)
        self.eta = ThermoPropsSI('V', 'P', P, 'H', h, fluid)

        self.A = math.pi * self.d_hyd ** 2 / 4
        self.V = m / (self.rho * self.A) if self.A > 0 else 0.0
        self.Re = self.rho * self.V * self.d_hyd / self.eta if self.eta > 0 else 0.0

        k_d = self.K / self.d_hyd
        self.lambda_FRI = self._friction_factor(self.Re, k_d)

        res = zeta_curved_bend(
            self.delta, self.R_0 / self.d_hyd, self.Re, self.lambda_FRI,
            rel_roughness=k_d, aspect_ratio=self.aspect_ratio,
            correlation=self.correlation,
            apply_reynolds_factor=self.apply_reynolds_factor,
            apply_roughness_factor=self.apply_roughness_factor)
        self.ksi_loc_base = res['ksi_loc']
        self.ksi_fr = res['ksi_fr']
        self.A1, self.B1, self.C1 = res['A1'], res['B1'], res['C1']
        self.kRe, self.kD = res['kRe'], res['kD']
        self.A2, self.regime = res['A2'], res['regime']
        self.out_of_domain = res['out_of_domain']
        self.domain_note = res['domain_note']

        self.ksi_loc = self.ksi_loc_base * handbook_local_multiplier(
            self.Re,
            apply_corrections=self.apply_handbook_corrections,
            roughness_multiplier=self.handbook_roughness_multiplier,
            aspect_ratio=self.handbook_aspect_ratio,
        )

        ksi_total = self.ksi_loc + self.ksi_fr
        self.delta_P = ksi_total * 0.5 * self.rho * self.V ** 2

        # Connecteur sortie (isenthalpique). Propagation de pression bidirectionnelle
        # (aval->amont si Outlet.P imposee, sinon forward) via le mixin.
        self.Outlet.fluid = fluid
        self.Outlet.h = h
        self.Outlet.F = m
        self._propagate_pressure(self.delta_P)

        delta_deg = math.degrees(self.delta)
        self.df = pd.DataFrame(
            {'CurvedBend': [self.Timestamp, fluid, m, self.d_hyd * 1000,
                            self.R_0 / self.d_hyd, delta_deg,
                            self.V, self.Re, self.correlation, self.regime,
                            self.ksi_loc_base, self.ksi_loc, self.ksi_fr,
                            self.lambda_FRI,
                            self.delta_P, self.delta_P / 100]},
            index=['Timestamp', 'fluid', 'F_kgs', 'd_hyd_mm',
                   'R0_d_hyd', 'delta_deg',
                   'V_ms', 'Re', 'correlation', 'regime',
                   'ksi_loc_base', 'ksi_loc', 'ksi_fr', 'lambda_FRI',
                   'dP_Pa', 'dP_mbar'])
        finalize_df(self)  # lignes communes P_in/P_out/F (results_frame)

    def network_plot_kwargs(self):
        dn = int(self.d_hyd * 1000)
        Re = self.Re or 0.0
        regime = "Laminaire" if Re < 2300 else ("Turbulent" if Re > 4000 else "Transitoire")
        info = [
            "DN: %d mm" % dn,
            "Section: %.2f cm²" % ((self.A or 0.0) * 1e4),
            "Vitesse actuelle: %.2f m/s" % (self.V or 0.0),
            "ξ local: %.3f" % (self.ksi_loc or 0.0),
            "Reynolds: %.0f (%s)" % (Re, regime),
        ]
        return dict(
            dp_series=[("delta_P", "Coude arrondi")],
            set_flow=lambda m, F: setattr(m.Inlet, "F", F),
            get_flow=lambda m: m.Inlet.F,
            area=self.A,
            title="Courbe de réseau - Coude arrondi DN%d" % dn,
            curve_label="Coude arrondi DN%d (Re=%.0f)" % (dn, Re),
            info=info, regime=regime,
        )

    def Plot(self):
        """Courbe de réseau (perte de charge vs débit) + point de fonctionnement."""
        from ThermodynamicCycles.Hydraulic.network_plot import plot_pressure_network
        return plot_pressure_network(self, **self.network_plot_kwargs())
