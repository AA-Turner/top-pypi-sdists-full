"""Agitator -- puissance absorbée et pompage d'un agitateur en cuve (COMPORTEMENT).

Le mobile, son diamètre et sa vitesse sont connus ; on calcule la puissance,
le débit de pompage et le temps de mélange. Le choix de la vitesse et du
diamètre est dans ``AgitatorDesign`` ; le film thermique d'une cuve agitée
dans ``BatchVesselDesign``.

    Re = N d^2 rho/mu                 Fr = N^2 d/g        (éq. 3 et 9)
    P  = Np rho N^3 d^5                                   (éq. 10)
    Qp = NQp N d^3     Qc = 1,8 Qp                        (éq. 24, § 3.2.2)
    H* = P/(Qp rho g)  Vp = pi N d                        (éq. 29 et 31)
    N en tr/s, d = diamètre du mobile, D = diamètre de la cuve.

SOURCE : Roustan, Pharamond et Line 2002, *Agitation. Mélange - Concepts
théoriques de base*, Techniques de l'Ingénieur J 3 800 ; nombres de puissance
et de pompage : Roustan 2000, formulaire J 3 802, tableau 3 p. 5-6.

NOMBRE DE PUISSANCE
  * mobile du catalogue ``MOBILES`` : palier turbulent Np0, cuve à chicanes.
    Domaine contrôlé (J 3 800 p. 11) : 0,2 <= d/D <= 0,5 et 2 <= H/d <= 4 ;
    Re > 10^4. Le début du palier va de 10^4 à 10^5 selon le mobile (p. 10) :
    entre les deux, ``palier_incertain`` vaut True.
  * mobile 'personnalise' : ``Np`` lu à CE régime, ou ``courbe_Np`` (points
    [Re, Np] du constructeur, interpolation log-log, refus hors des points).
``facteur_Np`` corrige Np : pour une ancre ou un ruban hélicoïdal, Np est
proportionnel à la hauteur mouillée (Perry 2008 p. 18-28 et 18-29).

LIMITES, DÉCLARÉES : liquide newtonien, sans gaz injecté ; cuve sans chicanes
(vortex, éq. 16 à 18) refusée pour un mobile du catalogue. Le tableau 3 donne,
pour une même turbine à 6 pales, Np0 de 4,6 à 6,4 selon le constructeur : la
puissance calculée porte au moins cette dispersion. Puissance au mobile, sans
pertes de garniture, de réducteur ni de moteur.
``fluids.mixing`` n'offre ni nombre de puissance ni pompage (vérifié) ; son
``agitator_time_homogeneous`` (temps de mélange) suit une autre corrélation.

VALIDATION (test/Reference/test_roustan_2002_agitation.py, 22/12/2026)
---------------------------------------------------------------------
Calculé / publié :
  J 3 800 § 5.1 à 5.3 p. 16, hélice marine 0,3 m à 6 tr/s : Re 1,8e5 / 1,8e5 ;
  P 233,0 / 233 W ; P/V 407 / 410 W/m3 ; Vp 5,65 / 5,6 m/s ; Qp 0,0891 / 0,089
  m3/s ; tp 6,43 / 6,4 s ; tc 3,57 / 3,6 s ; tM 9,0 / 9 s, puis 7,15 / 7,2 s
  (99 %) et 10,26 / 10,3 s (99,9 %).
  J 3 800 tableau 7 p. 17, trois mobiles de 50 W : N, Re, Vp, Qp, H*, Qp/H* à
  2 % près (valeurs publiées à deux chiffres).
  Perry 2008 Example 1 p. 18-29, ruban hélicoïdal, Np = 27,5 x 0,85 lu par
  l'ouvrage : 26,2 / 26,2 hp ; Re 11,0 / 10,6 (+3,4 %) : le facteur d'unités
  10,4 de l'éq. 18-23 de Perry vaut 10,75 en conversion exacte.
"""
import math

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.References import cite
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

CITATION = cite('roustan_2002_j3800', chapter='3 et 5', page='9-17')
CITATION_MOBILES = cite('roustan_2000_j3802', table='3', page='5-6')

G = 9.81                    # m/s2, valeur de J 3 800 p. 9
QC_SUR_QP = 1.8             # J 3 800 § 3.2.2 p. 11, quel que soit le mobile

#: Np0 et NQp en régime turbulent, cuve à chicanes (J 3 802 tableau 3) ; temps de mélange (J 3 800 tableau 5) :
#: N tM = k1 (D/d)^2 ; (N/K)(d/D)^n = k2, bornes de d/D de la formulation 2.
MOBILES = {
    # repère A1, 3 pales, pas = d ; valeurs reprises par J 3 800 § 5.1 et 5.2
    'helice_marine': {'Np': 0.37, 'NQp': 0.55, 'k1': 6.0, 'k2': 0.90, 'n': 2.0, 'plage': (0.10, 0.45)},
    # repère A2, 4 pales inclinées, w/d = 0,20 (Bruxelmane ; Lumpp TA 4)
    'turbine_4_pales_inclinees': {'Np': 1.5, 'NQp': 0.75},
    # repère R1, w/d = 0,20, l/d = 0,25 ; Np = 5,5 « valeur moyenne » de J 3 800 tableau 7
    'turbine_disque_6_pales': {'Np': 5.5, 'NQp': 0.80, 'k1': 4.0, 'k2': 0.5, 'n': 2.3, 'plage': (0.23, 0.43)},
}


def _positif(nom, valeur):
    if valeur is None or not math.isfinite(valeur) or valeur <= 0.0:
        raise ValueError("%s doit être un nombre strictement positif (reçu %r)." % (nom, valeur))
    return float(valeur)


def donnees_mobile(mobile):
    """Ligne du catalogue ; refus nommé si le mobile n'y est pas."""
    if mobile not in MOBILES:
        raise ValueError("mobile %r inconnu (catalogue : %s ; sinon 'personnalise' avec Np ou courbe_Np)."
                         % (mobile, ', '.join(MOBILES)))
    return MOBILES[mobile]


def verifier_geometrie(d, D, H):
    """Domaine des nombres de puissance du catalogue, J 3 800 p. 11."""
    eps = 1e-9
    if not 0.2 - eps <= d / D <= 0.5 + eps:
        raise ValueError("d/D = %.3f hors du domaine 0,2 - 0,5 des nombres de puissance (J 3 800 p. 11)." % (d / D))
    if not 2.0 - eps <= H / d <= 4.0 + eps:
        raise ValueError("H/d = %.2f hors du domaine 2 - 4 des nombres de puissance (J 3 800 p. 11)." % (H / d))


def reynolds(N, d, rho, mu):
    return N * d * d * rho / mu


def np_courbe(Re, courbe):
    """Np interpolé en log-log sur les points [Re, Np] d'un constructeur, sans extrapolation."""
    points = sorted((_positif('Re de courbe_Np', r), _positif('Np de courbe_Np', n)) for r, n in courbe)
    if len(points) < 2 or any(a[0] == b[0] for a, b in zip(points, points[1:])):
        raise ValueError("courbe_Np : au moins deux points [Re, Np] de Re distincts.")
    if not points[0][0] <= Re <= points[-1][0]:
        raise ValueError("Re = %.4g hors de la courbe fournie (%.4g à %.4g)." % (Re, points[0][0], points[-1][0]))
    for (r1, n1), (r2, n2) in zip(points, points[1:]):
        if Re <= r2:
            return n1 * (n2 / n1) ** (math.log(Re / r1) / math.log(r2 / r1))


def temps_melange(mobile, N, d, D, Re, degre=None):
    """Temps de mélange (s), J 3 800 tableau 5 p. 12, cuve à chicanes.

    ``degre`` None : formulation 1 (degré > 99 %). Sinon degré de mélange en
    fraction (0,99) : formulation 2, tM = ln(2/A)/K avec A = 1 - degré.
    """
    m = donnees_mobile(mobile)
    if 'k1' not in m:
        raise ValueError("temps de mélange : J 3 800 ne donne pas de corrélation pour %r." % mobile)
    if Re <= 1e4:
        raise ValueError("temps de mélange : corrélation valable pour Re > 10^4 (Re = %.4g)." % Re)
    if degre is None:
        return m['k1'] * (D / d) ** 2 / N
    if not 0.0 < degre < 1.0:
        raise ValueError("degré de mélange : fraction entre 0 et 1 (reçu %r)." % (degre,))
    bas, haut = m['plage']
    if not bas < d / D < haut:
        raise ValueError("d/D = %.3f hors du domaine %.2f - %.2f de la formulation 2." % (d / D, bas, haut))
    return math.log(2.0 / (1.0 - degre)) * m['k2'] * (D / d) ** m['n'] / N


class Object:
    """Agitateur en cuve. Le liquide traverse Inlet -> Outlet et reçoit la puissance dissipée.

    ``Inlet.F`` nul ou absent : cuve fermée, l'état de sortie est celui
    d'entrée et ``P_W`` reste à inclure dans le bilan de la cuve.
    """
    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    INTERFACE = {
        'titre': 'Agitateur en cuve : puissance et pompage',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'd_m', 'l': 'Diamètre du mobile', 'u': 'm', 'defaut': 0.3},
            {'k': 'D_cuve_m', 'l': 'Diamètre de la cuve', 'u': 'm', 'defaut': 0.9},
            {'k': 'H_m', 'l': 'Hauteur de liquide', 'u': 'm', 'defaut': 0.9},
            {'k': 'N_tr_min', 'l': 'Vitesse de rotation', 'u': 'tr/min', 'defaut': 360.0},
            {'k': 'rho', 'l': 'Masse volumique (vide = fluide d\'entrée)', 'u': 'kg/m3', 'defaut': None},
            {'k': 'mu', 'l': 'Viscosité dynamique (vide = fluide d\'entrée)', 'u': 'Pa.s', 'defaut': None},
            {'k': 'Np', 'l': 'Nombre de puissance (mobile personnalisé)', 'u': '-', 'defaut': None},
            {'k': 'NQp', 'l': 'Nombre de pompage (mobile personnalisé)', 'u': '-', 'defaut': None},
            {'k': 'facteur_Np', 'l': 'Correction de Np (hauteur mouillée)', 'u': '-', 'defaut': 1.0},
            {'k': 'n_mobiles', 'l': 'Nombre de mobiles sur l\'arbre', 'u': '-', 'defaut': 1},
            {'k': 'degre_melange', 'l': 'Degré de mélange (vide = formulation 1)', 'u': '-', 'defaut': None},
        ],
        'choix': [
            {'k': 'mobile', 'l': 'Mobile',
             'options': ['helice_marine', 'turbine_4_pales_inclinees', 'turbine_disque_6_pales', 'personnalise'],
             'defaut': 'helice_marine'},
            {'k': 'chicanes', 'l': 'Cuve à chicanes', 'options': [True, False], 'defaut': True},
        ],
        'resultats': [
            {'k': 'Re', 'l': 'Nombre de Reynolds', 'u': '-'},
            {'k': 'Fr', 'l': 'Nombre de Froude', 'u': '-'},
            {'k': 'Np_calc', 'l': 'Nombre de puissance retenu', 'u': '-'},
            {'k': 'P_W', 'l': 'Puissance au mobile', 'u': 'W'},
            {'k': 'P_V_W_m3', 'l': 'Puissance par volume de liquide', 'u': 'W/m3'},
            {'k': 'couple_Nm', 'l': "Couple à l'arbre", 'u': 'N.m'},
            {'k': 'Vp_m_s', 'l': 'Vitesse périphérique', 'u': 'm/s'},
            {'k': 'Qp_m3_s', 'l': 'Débit de pompage', 'u': 'm3/s'},
            {'k': 'Qc_m3_s', 'l': 'Débit de circulation', 'u': 'm3/s'},
            {'k': 'H_theorique_m', 'l': 'Hauteur théorique créée', 'u': 'm'},
            {'k': 'tp_s', 'l': 'Temps de pompage', 'u': 's'},
            {'k': 'tc_s', 'l': 'Temps de circulation', 'u': 's'},
            {'k': 'tM_s', 'l': 'Temps de mélange', 'u': 's'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()
        self.mobile = 'helice_marine'
        self.chicanes = True
        self.d_m = 0.3
        self.D_cuve_m = 0.9
        self.H_m = 0.9
        self.N_tr_min = 360.0
        self.rho = None
        self.mu = None
        self.Np = None
        self.NQp = None
        self.courbe_Np = None
        self.facteur_Np = 1.0
        self.n_mobiles = 1
        self.degre_melange = None
        for r in ('rho_calc', 'mu_calc', 'Re', 'Fr', 'Np_calc', 'palier_incertain', 'V_m3', 'P_W', 'P_V_W_m3',
                  'couple_Nm', 'Vp_m_s', 'Qp_m3_s', 'Qc_m3_s', 'H_theorique_m', 'tp_s', 'tc_s', 'tM_s'):
            setattr(self, r, None)
        self.df = []

    @vider_si_refus
    def calculate(self):
        d, D, H = (_positif(n, getattr(self, n)) for n in ('d_m', 'D_cuve_m', 'H_m'))
        N = _positif('N_tr_min', self.N_tr_min) / 60.0
        facteur = _positif('facteur_Np', self.facteur_Np)
        n_mob = _positif('n_mobiles', self.n_mobiles)
        if n_mob != int(n_mob):
            raise ValueError("n_mobiles : nombre entier attendu (reçu %r)." % (self.n_mobiles,))
        if d >= D:
            raise ValueError("mobile de %.3f m dans une cuve de %.3f m." % (d, D))
        porte = self.Inlet.P is not None and self.Inlet.h is not None and self.Inlet.fluid is not None

        def propriete(nom, cle):
            if getattr(self, nom) is not None:
                return _positif(nom, getattr(self, nom))
            if not porte:
                raise ValueError("%s : valeur à saisir, ou fluide d'entrée à raccorder." % nom)
            return ThermoPropsSI(cle, 'P', self.Inlet.P, 'H', self.Inlet.h, self.Inlet.fluid)
        rho, mu = propriete('rho', 'D'), propriete('mu', 'V')
        self.rho_calc, self.mu_calc = rho, mu
        self.Re = reynolds(N, d, rho, mu)
        self.Fr = N * N * d / G
        self.palier_incertain = False
        if self.mobile == 'personnalise':
            if (self.Np is None) == (self.courbe_Np is None):
                raise ValueError("mobile personnalisé : donner Np (lu à ce régime) OU courbe_Np, sans défaut.")
            Np = _positif('Np', self.Np) if self.Np is not None else np_courbe(self.Re, self.courbe_Np)
            NQp = None if self.NQp is None else _positif('NQp', self.NQp)
        else:
            m = donnees_mobile(self.mobile)
            if self.Np is not None or self.NQp is not None or self.courbe_Np is not None:
                raise ValueError("Np, NQp et courbe_Np ne s'emploient qu'avec le mobile 'personnalise'.")
            if not self.chicanes:
                raise ValueError("cuve sans chicanes : le vortex change Np (J 3 800 éq. 16-18), non modélisé ; "
                                 "employer 'personnalise' avec la valeur du constructeur.")
            verifier_geometrie(d, D, H)
            if self.Re <= 1e4:
                raise ValueError("Re = %.4g : hors du palier turbulent (Re > 10^4), Np0 ne s'applique pas ; "
                                 "employer 'personnalise' avec courbe_Np." % self.Re)
            self.palier_incertain = self.Re < 1e5
            Np, NQp = m['Np'], m['NQp']
        self.Np_calc = Np * facteur
        # plusieurs mobiles : somme des puissances, première approximation (J 3 800 § 3.1.2.5 p. 11)
        self.P_W = n_mob * self.Np_calc * rho * N ** 3 * d ** 5
        self.V_m3 = math.pi / 4.0 * D * D * H
        self.P_V_W_m3 = self.P_W / self.V_m3
        self.couple_Nm = self.P_W / (2.0 * math.pi * N)
        self.Vp_m_s = math.pi * N * d
        self.Qp_m3_s = self.Qc_m3_s = self.H_theorique_m = self.tp_s = self.tc_s = self.tM_s = None
        # pompage et mélange : donnés pour UN mobile
        if NQp is not None and n_mob == 1:
            self.Qp_m3_s = NQp * N * d ** 3
            self.Qc_m3_s = QC_SUR_QP * self.Qp_m3_s
            self.H_theorique_m = self.P_W / (self.Qp_m3_s * rho * G)
            self.tp_s = self.V_m3 / self.Qp_m3_s
            self.tc_s = self.V_m3 / self.Qc_m3_s
        if n_mob == 1 and 'k1' in MOBILES.get(self.mobile, {}):
            self.tM_s = temps_melange(self.mobile, N, d, D, self.Re, self.degre_melange)
        elif self.degre_melange is not None:
            raise ValueError("degre_melange : aucune corrélation de temps de mélange pour ce montage.")

        if porte:
            self.Outlet.fluid = self.Inlet.fluid
            self.Outlet.P = self.Inlet.P
            self.Outlet.F = self.Inlet.F
            self.Outlet.h = self.Inlet.h + (self.P_W / self.Inlet.F if self.Inlet.F else 0.0)
        self.df = build_df(self, {
            'mobile': self.mobile, 'Re': self.Re, 'Fr': self.Fr, 'Np': self.Np_calc,
            'palier_incertain': self.palier_incertain, 'P_W': self.P_W, 'P_V_W_m3': self.P_V_W_m3,
            'couple_Nm': self.couple_Nm, 'Vp_m_s': self.Vp_m_s, 'Qp_m3_s': self.Qp_m3_s,
            'Qc_m3_s': self.Qc_m3_s, 'H_theorique_m': self.H_theorique_m, 'tp_s': self.tp_s,
            'tc_s': self.tc_s, 'tM_s': self.tM_s})
