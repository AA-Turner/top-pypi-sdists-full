"""Coil -- serpentin / tube lisse a grand rayon de courbure (Idel'chik, Diag. 6.2).

Ce que `CurvedBend` (Diagramme 6.1) refuse de traiter. Ce diagramme-la couvre
R0/D0 < 3 ; au-dela, le coude cesse d'etre une singularite et devient un
FROTTEMENT MAJORE : la source ne publie plus de zeta_loc du tout, mais un
coefficient de frottement de tube courbe, lambda_el, qui remplace lambda.

SOURCE
------
I. E. Idel'chik, *Handbook of Hydraulic Resistance*, 4e ed. revue et augmentee,
Begell House, 2008, DIAGRAMME 6.2, p.426-428 (exemplaire detenu,
`bibliographie/`). Titre imprime : << Tubes and channels (SMOOTH), smoothly
curved (R0/D0 >= 3) with any angle of the turn (COILS) ; l0/D0 >= 10 >>.

    zeta = dp / (rho w0^2 / 2) = 0.0175 . lambda_el . delta_deg . R0/Dh

0.0175 . delta_deg vaut delta en radians : zeta = lambda_el . L_dev / Dh. Le
serpentin est donc une longueur droite equivalente, a ceci pres que lambda_el
depend de la courbure en plus du Reynolds.

1. SECTION CIRCULAIRE -- deux publications sur la MEME page
-----------------------------------------------------------
(a) trois formules, selon le parametre X = Re.sqrt(D0/2R0) :

        50 < X < 600     lambda_el = 20   / Re^0.65 . (D0/2R0)^0.175
       600 < X < 1400    lambda_el = 10.4 / Re^0.55 . (D0/2R0)^0.225
      1400 < X < 5000    lambda_el = 5    / Re^0.45 . (D0/2R0)^0.275

(b) la table du graphe a (p.427), 8 bandes de R0/D0 x 13 valeurs de Re, de
    Re = 400 a Re = 10^5.

ELLES NE DONNENT PAS LE MEME RESULTAT. Ecarts mesures a R0/D0 = 3 (formule
rapportee a la table) : -12,5 % a Re = 400, -6 % a Re = 4000, -12 % a Re = 10^4.
A R0/D0 = 40 et Re = 3.10^4, l'ecart atteint -46 %, et la formule passe SOUS
le frottement du tube droit lisse (0,0145 contre 0,0240), ce qui est impossible.
Depuis le 23/12/2026 (VB9), 'auto' lit la TABLE dans ses colonnes
(400 <= Re <= 10^5), sinon la FORMULE si X est dans son domaine, avec pour
plancher le tube droit lisse (64/Re, Blasius 0,3164/Re^0,25). `lambda_source`
dit toujours laquelle a servi. 'historique' rend l'ancien 'auto' : la formule
d'abord, la table sinon, sans plancher.

2. SECTION CARREE
-----------------
    100 < Re.sqrt(a0/2R0) < 400 : lambda_el = 16.5 . X^0.35 / Re
    au-dela : table du graphe b (p.427), 4 valeurs de R0/a0.

3. SECTION RECTANGULAIRE (formules de Dementiyev et Aronov, p.397-398)
----------------------------------------------------------------------
    Re = (0.5-6).10^3   lambda_el = A_lam  . Re^-0.46
                        A_lam  = 1.97 + 49.1 (Dh/2R0)^1.32 (b0/a0)^0.37
    Re = (7-38).10^3    lambda_el = A_turb . Re^-0.25
                        A_turb = 0.316 + 8.65 (Dh/2R0)^1.32 (b0/a0)^0.34

Entre 6.10^3 et 7.10^3 la source ne publie rien : `OutOfTableError`.

⚠️ CE DIAGRAMME EST CELUI DES TUBES LISSES
-------------------------------------------
Le titre porte le mot << smooth >>, et le point 16 p.397 le chiffre : il vise
les tubes << made of glass, brass, lead, rubber, steel at Delta < 0.0002 >>.
Aucune correction de rugosite n'est publiee ici. Une rugosite relative
superieure a 2.10^-4 est donc SIGNALEE (`out_of_domain`), pas corrigee : il n'y
a rien a appliquer.
"""

import math

import pandas as pd

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.propagation import TwoPortPressureMixin
from ThermodynamicCycles.Hydraulic.CurvedBend import OutOfTableError
from ThermodynamicCycles.results_frame import finalize_df, stamp


SOURCE = ("I. E. Idel'chik, Handbook of Hydraulic Resistance, 4th ed., "
          "Begell House, 2008, Diagram 6.2, pp. 426-428")

SECTIONS = ('circular', 'square', 'rectangular')
LAMBDA_SOURCES = ('auto', 'formula', 'table', 'historique')

#: Domaine du diagramme : le Diagramme 6.1 (coudes) prend la main en dessous.
R_OVER_D_MIN = 3.0

#: Rugosite relative au-dela de laquelle le diagramme ne dit plus rien
#: (point 16, p.397 : << steel at Delta < 0.0002 >>).
RUGOSITE_LISSE_MAX = 2.0e-4

#: Bornes du parametre X = Re.sqrt(D0/2R0) des trois formules (p.426).
X_FORMULE_MIN = 50.0
X_FORMULE_MAX = 5000.0

#: Les trois formules, telles qu'imprimees : (X_max, coefficient, exposant de
#: Re, exposant de D0/2R0).
FORMULES_CIRCULAIRES = ((600.0, 20.0, 0.65, 0.175),
                        (1400.0, 10.4, 0.55, 0.225),
                        (5000.0, 5.0, 0.45, 0.275))

#: Colonnes Re de la table du graphe a (p.427), en Re x 10^-3.
LAMBDA_EL_RE_KILO = (0.4, 0.6, 0.8, 1.0, 2.0, 4.0, 6.0,
                     8.0, 10.0, 20.0, 30.0, 50.0, 100.0)

#: Table lambda_el du graphe a, section circulaire (p.427), recopiee ligne par
#: ligne. Chaque entree : (libelle imprime de la bande, R0/D0 representatif,
#: les 13 valeurs). Le representatif est le milieu de la bande imprimee ; la
#: derniere ligne, imprimee << >50 >>, vaut telle quelle des R0/D0 >= 50.
LAMBDA_EL_TABLE = (
    ('3.0-3.2', 3.1, (0.34, 0.26, 0.22, 0.19, 0.12, 0.078, 0.063,
                      0.058, 0.055, 0.050, 0.048, 0.046, 0.044)),
    ('3.8-4.0', 3.9, (0.30, 0.23, 0.19, 0.17, 0.11, 0.070, 0.060,
                      0.055, 0.052, 0.047, 0.045, 0.044, 0.042)),
    ('4.3-4.5', 4.4, (0.28, 0.22, 0.18, 0.16, 0.10, 0.065, 0.056,
                      0.052, 0.049, 0.045, 0.043, 0.041, 0.040)),
    ('5.0-8.0', 6.5, (0.26, 0.20, 0.16, 0.14, 0.09, 0.060, 0.052,
                      0.049, 0.047, 0.043, 0.042, 0.040, 0.038)),
    ('10-15', 12.5, (0.24, 0.18, 0.15, 0.13, 0.08, 0.055, 0.043,
                     0.040, 0.038, 0.034, 0.033, 0.030, 0.028)),
    ('20-25', 22.5, (0.22, 0.16, 0.14, 0.12, 0.075, 0.048, 0.040,
                     0.037, 0.035, 0.030, 0.029, 0.027, 0.026)),
    ('30-50', 40.0, (0.20, 0.15, 0.13, 0.11, 0.070, 0.045, 0.038,
                     0.035, 0.033, 0.028, 0.027, 0.025, 0.023)),
    ('>50', 50.0, (0.18, 0.135, 0.105, 0.090, 0.052, 0.040, 0.035,
                   0.032, 0.030, 0.025, 0.023, 0.022, 0.020)),
)

#: Colonnes Re de la table du graphe b (section carree, p.427), en Re x 10^-3.
LAMBDA_EL_CARRE_RE_KILO = (0.4, 0.6, 0.8, 1.0, 1.5, 2.0, 2.5,
                           3.0, 4.0, 6.0, 8.0, 10.0, 20.0)

#: Table lambda_el du graphe b, section carree (p.427) : (R0/a0, valeurs).
#: La premiere ligne N'EST PAS monotone (0.140 a Re = 1500 puis 0.148 a
#: Re = 2000) : c'est ce qui est imprime, ce n'est pas corrige ici.
LAMBDA_EL_CARRE_TABLE = (
    (1.70, (0.272, 0.210, 0.172, 0.160, 0.140, 0.148, 0.140,
            0.136, 0.132, 0.120, 0.112, 0.108, 0.092)),
    (3.40, (0.240, 0.180, 0.152, 0.132, 0.112, 0.112, 0.108,
            0.104, 0.096, 0.088, 0.080, 0.076, 0.072)),
    (6.85, (0.212, 0.160, 0.136, 0.116, 0.092, 0.080, 0.072,
            0.068, 0.061, 0.052, 0.048, 0.044, 0.040)),
    (13.7, (0.188, 0.142, 0.120, 0.104, 0.080, 0.068, 0.060,
            0.056, 0.048, 0.044, 0.040, 0.038, 0.034)),
)

#: Domaine de la formule de la section carree (p.427).
X_CARRE_MIN, X_CARRE_MAX = 100.0, 400.0

#: Domaines des deux formules de la section rectangulaire (p.428).
RE_RECT_LAM = (0.5e3, 6.0e3)
RE_RECT_TURB = (7.0e3, 38.0e3)


def _interp_log(xs, ys, x):
    """Interpolation en log-log : les graphes du diagramme sont bilogarithmiques
    et lambda_el y suit des droites. Interpoler lineairement en Re ferait une
    autre lecture du MEME graphe, moins fidele."""
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(1, len(xs)):
        if x <= xs[i]:
            t = ((math.log(x) - math.log(xs[i - 1]))
                 / (math.log(xs[i]) - math.log(xs[i - 1])))
            return math.exp(math.log(ys[i - 1])
                            + t * (math.log(ys[i]) - math.log(ys[i - 1])))
    return ys[-1]


def dean_parameter(Re, r_over_d):
    """X = Re.sqrt(D0 / 2R0), l'abscisse des formules et des graphes."""
    return float(Re) * math.sqrt(1.0 / (2.0 * float(r_over_d)))


def lambda_el_formula(Re, r_over_d):
    """Les trois formules de la section circulaire (p.426).

    Rend `(lambda_el, libelle du domaine)`. Leve `OutOfTableError` hors de
    50 < X < 5000 : les trois formules ne couvrent que cette bande, et rien
    n'autorise a prolonger la derniere.
    """
    Re = float(Re)
    r = float(r_over_d)
    X = dean_parameter(Re, r)
    if not (X_FORMULE_MIN < X < X_FORMULE_MAX):
        raise OutOfTableError(
            "Serpentin : X = Re.sqrt(D0/2R0) = %.0f hors du domaine "
            "%g < X < %g des trois formules du Diagramme 6.2 (p.426). "
            "La table du graphe a (p.427) couvre 400 <= Re <= 1e5 : poser "
            "lambda_source = 'table' pour la lire."
            % (X, X_FORMULE_MIN, X_FORMULE_MAX))
    borne_basse = X_FORMULE_MIN
    for X_max, coefficient, exposant_Re, exposant_courbure in FORMULES_CIRCULAIRES:
        if X < X_max:
            lam = (coefficient / Re ** exposant_Re
                   * (1.0 / (2.0 * r)) ** exposant_courbure)
            return lam, "%g < X < %g" % (borne_basse, X_max)
        borne_basse = X_max
    raise OutOfTableError("X = %.0f hors des trois formules" % X)  # inatteignable


def lambda_el_table(Re, r_over_d):
    """Lecture de la table du graphe a (p.427), section circulaire.

    Bilineaire : log-log en Re (le graphe est bilogarithmique), lineaire en
    R0/D0 entre les representatifs des bandes imprimees. Hors des colonnes
    (400 <= Re <= 10^5) la valeur est BORNEE aux extremites de la table, et
    l'appelant en est averti par `zeta_coil` -- c'est une lecture de bord de
    graphe, pas une extrapolation.
    """
    r = float(r_over_d)
    representatifs = [ligne[1] for ligne in LAMBDA_EL_TABLE]
    par_bande = [_interp_log(LAMBDA_EL_RE_KILO, ligne[2], float(Re) / 1.0e3)
                 for ligne in LAMBDA_EL_TABLE]
    if r <= representatifs[0]:
        return par_bande[0]
    if r >= representatifs[-1]:
        return par_bande[-1]
    for i in range(1, len(representatifs)):
        if r <= representatifs[i]:
            t = ((r - representatifs[i - 1])
                 / (representatifs[i] - representatifs[i - 1]))
            return par_bande[i - 1] + t * (par_bande[i] - par_bande[i - 1])
    return par_bande[-1]


def lambda_tube_droit_lisse(Re):
    """Tube droit lisse : 64/Re (laminaire) ou Blasius, la plus grande des deux
    valeurs. Plancher de lambda_el : la courbure n'enleve pas de frottement."""
    Re = float(Re)
    return max(64.0 / Re, 0.3164 / Re ** 0.25 if Re > 2300.0 else 0.0)


def lambda_el_square(Re, r_over_a):
    """Section carree (p.427) : formule dans 100 < X < 400, table au-dela.

    Rend `(lambda_el, origine)` ou origine vaut 'formule' ou 'table'.
    """
    Re = float(Re)
    X = dean_parameter(Re, r_over_a)
    if X_CARRE_MIN <= X <= X_CARRE_MAX:
        return 16.5 * X ** 0.35 / Re, 'formule'
    r = float(r_over_a)
    rapports = [ligne[0] for ligne in LAMBDA_EL_CARRE_TABLE]
    par_ligne = [_interp_log(LAMBDA_EL_CARRE_RE_KILO, ligne[1], Re / 1.0e3)
                 for ligne in LAMBDA_EL_CARRE_TABLE]
    if r <= rapports[0]:
        return par_ligne[0], 'table'
    if r >= rapports[-1]:
        return par_ligne[-1], 'table'
    for i in range(1, len(rapports)):
        if r <= rapports[i]:
            t = (r - rapports[i - 1]) / (rapports[i] - rapports[i - 1])
            return (par_ligne[i - 1]
                    + t * (par_ligne[i] - par_ligne[i - 1])), 'table'
    return par_ligne[-1], 'table'


def lambda_el_rectangular(Re, dh_over_2r0, b_over_a):
    """Section rectangulaire, formules de Dementiyev et Aronov (p.397, p.428).

    Rend `(lambda_el, regime)`. Leve `OutOfTableError` entre 6.10^3 et 7.10^3,
    et hors de 0.5.10^3 - 38.10^3 : la source ne publie rien dans ces trous.
    """
    Re = float(Re)
    if RE_RECT_LAM[0] <= Re <= RE_RECT_LAM[1]:
        A = (1.97 + 49.1 * float(dh_over_2r0) ** 1.32
             * float(b_over_a) ** 0.37)
        return A * Re ** -0.46, 'laminaire'
    if RE_RECT_TURB[0] <= Re <= RE_RECT_TURB[1]:
        A = (0.316 + 8.65 * float(dh_over_2r0) ** 1.32
             * float(b_over_a) ** 0.34)
        return A * Re ** -0.25, 'turbulent'
    raise OutOfTableError(
        "Serpentin rectangulaire : Re = %.0f hors des deux domaines publies "
        "(%.0f-%.0f laminaire, %.0f-%.0f turbulent, Diagramme 6.2 p.428). "
        "Entre 6e3 et 7e3 la source ne publie rien."
        % (Re, RE_RECT_LAM[0], RE_RECT_LAM[1],
           RE_RECT_TURB[0], RE_RECT_TURB[1]))


def zeta_coil(delta_rad, r_over_d, Re, section='circular', aspect_ratio=None,
              lambda_source='auto', rel_roughness=0.0, dh_over_d=1.0):
    """Coefficient de perte d'un serpentin, rapporte a rho.V^2/2.

    Rend un dict : lambda_el, lambda_source (celle qui a REELLEMENT servi),
    lambda_domain, ksi_total, X, out_of_domain (bool), domain_note (str).

    `lambda_source` : 'auto' (table dans ses colonnes, formule sinon, jamais
    sous le tube droit lisse), 'formula' (refuse hors domaine), 'table' ou
    'historique' (ancien 'auto' : formule d'abord, sans plancher).
    """
    if section not in SECTIONS:
        raise ValueError("section inconnue %r ; attendu %s"
                         % (section, " | ".join(SECTIONS)))
    if lambda_source not in LAMBDA_SOURCES:
        raise ValueError("lambda_source inconnue %r ; attendu %s"
                         % (lambda_source, " | ".join(LAMBDA_SOURCES)))
    r = float(r_over_d)
    if r <= 0:
        raise ValueError("R0/D0 doit etre > 0, recu %r" % (r,))
    Re = float(Re)
    notes = []
    X = dean_parameter(Re, r)

    if section == 'rectangular':
        if aspect_ratio is None:
            raise ValueError(
                "Serpentin rectangulaire : le rapport b0/a0 est obligatoire "
                "(parametre aspect_ratio) -- il entre dans A_lam et A_turb.")
        lam, domaine = lambda_el_rectangular(Re, float(dh_over_d) / (2.0 * r),
                                             aspect_ratio)
        origine = 'formula'
    elif section == 'square':
        lam, origine_carre = lambda_el_square(Re, r)
        origine = 'formula' if origine_carre == 'formule' else 'table'
        domaine = ('%g < X < %g' % (X_CARRE_MIN, X_CARRE_MAX)
                   if origine == 'formula' else 'graphe b (p.427)')
    else:
        dans_le_domaine = X_FORMULE_MIN < X < X_FORMULE_MAX
        dans_la_table = (LAMBDA_EL_RE_KILO[0] * 1e3 <= Re
                         <= LAMBDA_EL_RE_KILO[-1] * 1e3)
        if (lambda_source == 'table'
                or (lambda_source == 'auto'
                    and (dans_la_table or not dans_le_domaine))
                or (lambda_source == 'historique' and not dans_le_domaine)):
            lam, origine, domaine = (lambda_el_table(Re, r), 'table',
                                     'graphe a (p.427)')
            if not dans_la_table:
                notes.append(
                    "Re = %.0f hors des colonnes de la table (400 a 1e5) : "
                    "lambda_el est borne a la valeur de bord" % Re)
        else:
            lam, domaine = lambda_el_formula(Re, r)
            origine = 'formula'
        if lambda_source == 'auto' and not dans_la_table and Re > 0:
            droit = lambda_tube_droit_lisse(Re)
            if lam < droit:
                lam, origine = droit, 'straight'
                domaine = 'plancher : tube droit lisse'
                notes.append("lecture du Diagramme 6.2 sous le frottement du "
                             "tube droit : valeur du tube droit lisse retenue")

    ksi = lam * float(delta_rad) * r / float(dh_over_d)

    if r < R_OVER_D_MIN:
        notes.append(
            "R0/D0 = %.2f < 3 : c'est le Diagramme 6.1 (coudes) qui "
            "s'applique, pas le 6.2 (serpentins)" % r)
    if float(rel_roughness) > RUGOSITE_LISSE_MAX:
        notes.append(
            "rugosite relative %.1e > %.0e : le Diagramme 6.2 est celui des "
            "tubes LISSES (point 16 p.397) et ne publie aucune correction de "
            "rugosite -- aucune n'est appliquee"
            % (float(rel_roughness), RUGOSITE_LISSE_MAX))
    return dict(lambda_el=lam, lambda_source=origine, lambda_domain=domaine,
                ksi_total=ksi, X=X, out_of_domain=bool(notes),
                domain_note="; ".join(notes))


class Object(TwoPortPressureMixin):
    """Serpentin lisse a grand rayon de courbure (Idel'chik, Diagramme 6.2).

    `delta` est l'angle TOTAL parcouru : une spire vaut 2.pi, N spires valent
    N.2.pi. La source l'ecrit << with any angle of the turn >>.
    """

    INTERFACE = {
        'titre': 'Serpentin (Idelchik)',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'd_hyd', 'l': 'Diamètre hydraulique', 'u': 'm', 'defaut': 0.02},
            {'k': 'R_0', 'l': "Rayon d'enroulement", 'u': 'm', 'defaut': 0.1},
            {'k': 'delta', 'l': 'Angle total', 'u': 'rad', 'defaut': 6.283185307179586},
            {'k': 'turns', 'l': 'Nombre de spires (impose delta)', 'u': '-', 'defaut': None},
            {'k': 'K', 'l': 'Rugosité', 'u': 'm', 'defaut': 1.5e-06},
            {'k': 'aspect_ratio', 'l': 'Rapport b0/a0 (section rectangulaire)', 'u': '-', 'defaut': None},
        ],
        'choix': [
            {'k': 'section', 'l': 'Section', 'options': ['circular', 'square', 'rectangular'], 'defaut': 'circular'},
            {'k': 'lambda_source', 'l': 'Source du coefficient de frottement', 'options': ['auto', 'formula', 'table', 'historique'], 'defaut': 'auto'},
        ],
        'resultats': [
            {'k': 'delta_P', 'l': 'Perte de charge', 'u': 'Pa'},
            {'k': 'ksi_total', 'l': 'Coefficient de perte de charge total', 'u': '-'},
            {'k': 'Re', 'l': 'Nombre de Reynolds', 'u': '-'},
            {'k': 'V', 'l': 'Vitesse', 'u': 'm/s'},
            {'k': 'L_dev', 'l': 'Longueur développée', 'u': 'm'},
            {'k': 'out_of_domain', 'l': 'Hors domaine de validité', 'u': '-'},
        ],
    }

    def __init__(self):
        self.Timestamp = None

        self.Inlet = FluidPort()
        self.Outlet = FluidPort()

        # Parametres
        self.d_hyd = 0.02                # m -- diametre (Dh si non circulaire)
        self.R_0 = 0.10                  # m -- rayon d'enroulement
        self.delta = 2.0 * math.pi       # rad -- angle total (1 spire)
        self.turns = None                # spires ; si renseigne, impose delta
        self.K = 0.0015e-3               # m -- rugosite (diagnostic seulement)
        self.section = 'circular'        # circular | square | rectangular
        self.aspect_ratio = None         # b0/a0, obligatoire si rectangular
        self.lambda_source = 'auto'      # auto | formula | table | historique

        # Sorties
        self.rho = None
        self.eta = None
        self.A = None
        self.V = None
        self.Re = None
        self.X = None                    # Re.sqrt(D0/2R0)
        self.lambda_el = None
        self.lambda_source_used = None
        self.lambda_domain = None
        self.ksi_total = None
        self.L_dev = None                # longueur developpee (m)
        self.out_of_domain = False
        self.domain_note = ''
        self.delta_P = None              # Pa
        self.df = []

        self._wire_pressure_callbacks()

    def calculate(self):
        stamp(self)
        if self.turns is not None:
            self.delta = 2.0 * math.pi * float(self.turns)

        fluid = self.Inlet.fluid
        P = self._pressure_ref()
        h = self.Inlet.h
        m = self.Inlet.F if self.Inlet.F is not None else 0.0

        self.rho = ThermoPropsSI('D', 'P', P, 'H', h, fluid)
        self.eta = ThermoPropsSI('V', 'P', P, 'H', h, fluid)

        self.A = math.pi * self.d_hyd ** 2 / 4
        self.V = m / (self.rho * self.A) if self.A > 0 else 0.0
        self.Re = (self.rho * self.V * self.d_hyd / self.eta
                   if self.eta > 0 else 0.0)
        self.L_dev = float(self.delta) * self.R_0

        res = zeta_coil(self.delta, self.R_0 / self.d_hyd, self.Re,
                        section=self.section, aspect_ratio=self.aspect_ratio,
                        lambda_source=self.lambda_source,
                        rel_roughness=self.K / self.d_hyd)
        self.lambda_el = res['lambda_el']
        self.lambda_source_used = res['lambda_source']
        self.lambda_domain = res['lambda_domain']
        self.ksi_total = res['ksi_total']
        self.X = res['X']
        self.out_of_domain = res['out_of_domain']
        self.domain_note = res['domain_note']

        self.delta_P = self.ksi_total * 0.5 * self.rho * self.V ** 2

        self.Outlet.fluid = fluid
        self.Outlet.h = h
        self.Outlet.F = m
        self._propagate_pressure(self.delta_P)

        self.df = pd.DataFrame(
            {'Coil': [self.Timestamp, fluid, m, self.d_hyd * 1000,
                      self.R_0 / self.d_hyd, math.degrees(self.delta),
                      self.L_dev, self.V, self.Re, self.X,
                      self.lambda_el, self.lambda_source_used,
                      self.ksi_total, self.delta_P, self.delta_P / 100]},
            index=['Timestamp', 'fluid', 'F_kgs', 'd_hyd_mm',
                   'R0_d_hyd', 'delta_deg',
                   'L_dev_m', 'V_ms', 'Re', 'X',
                   'lambda_el', 'lambda_source',
                   'ksi_total', 'dP_Pa', 'dP_mbar'])
        finalize_df(self)

    def network_plot_kwargs(self):
        dn = int(self.d_hyd * 1000)
        Re = self.Re or 0.0
        info = [
            "DN: %d mm" % dn,
            "R0/D0: %.1f" % (self.R_0 / self.d_hyd),
            "Longueur developpee: %.2f m" % (self.L_dev or 0.0),
            "lambda_el: %.4f (%s)" % (self.lambda_el or 0.0,
                                      self.lambda_source_used or '-'),
            "Reynolds: %.0f" % Re,
        ]
        return dict(
            dp_series=[("delta_P", "Serpentin")],
            set_flow=lambda m, F: setattr(m.Inlet, "F", F),
            get_flow=lambda m: m.Inlet.F,
            area=self.A,
            title="Courbe de réseau - Serpentin DN%d" % dn,
            curve_label="Serpentin DN%d (Re=%.0f)" % (dn, Re),
            info=info, regime="Serpentin",
        )

    def Plot(self):
        """Courbe de réseau (perte de charge vs débit) + point de fonctionnement."""
        from ThermodynamicCycles.Hydraulic.network_plot import plot_pressure_network
        return plot_pressure_network(self, **self.network_plot_kwargs())
