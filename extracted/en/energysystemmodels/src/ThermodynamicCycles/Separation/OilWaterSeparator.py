# -*- coding: utf-8 -*-
"""Séparateur huile / eau gravitaire (décanteur liquide-liquide) de dimensions connues (COMPORTEMENT).

Chaque couche est traversée par les gouttes de l'autre phase. Une goutte est séparée si elle atteint
l'interface avant la sortie ; sa vitesse suit la loi de Stokes :

    u = g d^2 (rho_H - rho_L)/(18 mu_c)          mu_c : viscosité de la couche traversée
    vertical     u nécessaire = Q/A              (A : section de la cuve)
    horizontal   'trajet'          u = h Q/(A_c L)   h, A_c : hauteur et section de la couche (Couper)
                 'aire_interface'  u = Q/(w L)       w : largeur de l'interface (Towler, éq. 16.9)

``d_min_light`` : plus petite goutte légère (huile) séparée de la couche lourde ; ``d_min_heavy`` :
plus petite goutte lourde (eau) séparée de la couche légère. ``load`` compare la vitesse nécessaire à
celle de la goutte ``d_drop`` (plafonnée à ``u_max``), pour la phase dispersée ; ``load`` > 1 : cette
goutte est entraînée. ``Q_max`` est le débit total admissible, à proportions constantes.

Phase dispersée 'auto' : psi = (Q_L/Q_H)(rho_L mu_H/(rho_H mu_L))^0,3, < 0,5 légère, > 2 lourde, entre
les deux inversion possible : les deux couches sont contrôlées (Couper, éq. 18.5).

Interface : ``z_interface`` imposée (régulation de niveau), ou déduite des deux déversoirs par
l'équilibre des pressions z_H = (z_L - z_i) rho_L/rho_H + z_i (Towler, éq. 16.8). Hauteurs depuis le fond.

SOURCES (``references()``) : Towler & Sinnott 2022, § 16.4.1, p. 605 à 608 ; Couper et al. 2010,
§ 18.3, p. 642 à 644 ; Richardson et al. 2002, p. 150 et 151 (traînée des gouttes).

VALIDATION (test/Reference/test_vb112_separators.py), calculé / publié
    Towler, Example 16.4, p. 607 et 608 (huile 1000 kg/h, eau 5000 kg/h, cuve de 1,16 m2) :
        goutte de 150 um 1,226 / 1,2 mm/s ; goutte d'eau entraînée 121 / 120 um ; déversoir 2,064 / 2,06 m.
    Couper, Example 18.1, p. 644 (huile 180 ft3/h, eau 640 ft3/h) : psi 0,1227 / 0,123 ; à la longueur
        publiée (12,25, 10,50 et 7,35 ft pour 3, 3,5 et 5 ft) la goutte séparée est de 150 / 150 um.

ÉCARTS DOCUMENTÉS, NON CORRIGÉS
    * Reynolds de l'exemple 18.1 : 8358 publié, 10 719 ici pour 3 ft (+28 %). Le livre divise le débit d'eau
      par la section ENTIÈRE du ballon, alors qu'il définit u p. 642 comme la vitesse de la phase
      continue, et prend bien A2 pour cette vitesse quelques lignes plus bas.
    * Temps de montée de l'exemple 18.1 : 6,34 min ici et par la formule du livre (2,1119 D), 6,14 min dans son
      tableau (-3 %), qui reprend le coefficient de l'arc mouillé (2,0456 D). Ses longueurs sont justes.
    * Exemple 16.4 : le livre arrondit le déversoir de 2,06 à 2,0 m. Cet arrondi ferait descendre
      l'interface de 1,20 à 0,56 m : avec 100 kg/m3 d'écart, elle bouge de 10 fois l'erreur de hauteur.

LIMITES
    * Écoulement piston, sans turbulence, coalescence ni émulsion ; pas de rendement par granulométrie.
    * Loi de Stokes (celle des deux exemples) refusée au-delà d'un Reynolds de goutte de 1 : erreur de 4 % à
      0,2 et d'environ 15 % à 1. ``drag_law='schiller_naumann'`` corrige la traînée par
      1 + 0,15 Re^0,687 jusqu'à Re = 1000 (Richardson, éq. 3.9 et table 3.1).
    * Ballon horizontal supposé plein ; ``L`` est la longueur utile de décantation, hors zones d'entrée
      et de sortie. Le Reynolds et son appréciation ne sont donnés qu'en horizontal.
    * Pertes de charge des conduites de sortie négligées dans l'équilibre des déversoirs.
"""
import math

from scipy.optimize import brentq

from ThermodynamicCycles.Separation._common import G, SeparationError, clear_results, one_of, positive
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

#: Reynolds de goutte au-delà duquel la loi est refusée (Richardson, p. 151)
RE_DROP_MAX = {'stokes': 1.0, 'schiller_naumann': 1000.0}
#: Couper p. 642 : Reynolds de la couche -> appréciation
FLOW_QUALITY = ((5000, 'peu de gêne'), (20000, 'gêne'), (50000, 'gêne majeure possible'))
DISPERSED = ('auto', 'legere', 'lourde', 'les_deux')


def stokes_velocity(d, delta_rho, mu):
    """Vitesse (m/s) d'une goutte de diamètre d (m) dans un liquide de viscosité mu (Pa.s)."""
    return G * d ** 2 * delta_rho / (18 * mu)


def _drag_correction(d, u, rho, mu, law, quoi='goutte'):
    """Rapport de la traînée à celle de Stokes ; refus hors du domaine de la loi choisie."""
    Re = rho * u * d / mu
    if Re > RE_DROP_MAX[law]:
        raise SeparationError('%s de %.0f um à %.2f mm/s : Reynolds %.2g, hors de la loi de %s (%g)%s' % (
            quoi, 1e6 * d, 1e3 * u, Re, {'stokes': 'Stokes', 'schiller_naumann': 'Schiller et Naumann'}[law],
            RE_DROP_MAX[law], " ; choisir drag_law='schiller_naumann'" if law == 'stokes' else ''))
    return 1.0 if law == 'stokes' else 1 + 0.15 * Re ** 0.687


def design_velocity(d, delta_rho, rho, mu, u_max, law='stokes'):
    """Vitesse de la goutte plafonnée à ``u_max`` (Towler, p. 606) ; rho, mu : liquide traversé."""
    u = stokes_velocity(d, delta_rho, mu)
    if law == 'schiller_naumann':
        k = u
        if k > u_max * (1 + 0.15 * (rho * u_max * d / mu) ** 0.687):
            return u_max
        u = brentq(lambda v: v * (1 + 0.15 * (rho * v * d / mu) ** 0.687) - k, 0.0, k, xtol=1e-18, rtol=1e-13)
    elif u >= u_max:
        return u_max
    _drag_correction(d, u, rho, mu, law)
    return u


def separated_drop(u, delta_rho, rho, mu, law='stokes'):
    """Diamètre (m) de la goutte dont la vitesse est u (m/s) : inverse de la loi de traînée."""
    d = math.sqrt(18 * mu * u / (G * delta_rho))
    if law == 'schiller_naumann':
        def gap(x):
            return stokes_velocity(x, delta_rho, mu) - u * (1 + 0.15 * (rho * u * x / mu) ** 0.687)
        high = 2 * d
        while gap(high) < 0:
            high *= 2
        d = brentq(gap, d, high, xtol=1e-18, rtol=1e-13)
    _drag_correction(d, u, rho, mu, law, quoi='plus petite goutte séparée (calculée),')
    return d


def dispersion_factor(Q_light, Q_heavy, rho_light, rho_heavy, mu_light, mu_heavy):
    """Critère de phase dispersée psi (Couper, éq. 18.5)."""
    return Q_light / Q_heavy * (rho_light * mu_heavy / (rho_heavy * mu_light)) ** 0.3


def dispersed_phase(psi):
    """'legere', 'lourde' ou 'les_deux' (inversion possible) d'après la table p. 643."""
    return 'legere' if psi < 0.5 else 'lourde' if psi > 2 else 'les_deux'


def circle_section(D, z):
    """Cercle de diamètre D coupé à la hauteur z : (section sous z, corde, arc mouillé sous z)."""
    a = 2 * math.acos(max(-1.0, min(1.0, 1 - 2 * z / D)))
    return D ** 2 / 8 * (a - math.sin(a)), D * math.sin(a / 2), D * a / 2


def layers(D, z):
    """Ballon horizontal plein : {'heavy' | 'light': (hauteur, section, diamètre hydraulique)}, corde."""
    A, w, S = circle_section(D, z)
    A_l, S_l = math.pi * D ** 2 / 4 - A, math.pi * D - S
    return {'heavy': (z, A, 4 * A / (w + S)), 'light': (D - z, A_l, 4 * A_l / (w + S_l))}, w


def flow_quality(Re):
    """Appréciation de l'écoulement (Couper, p. 642)."""
    return next((t for limit, t in FLOW_QUALITY if Re < limit), 'mauvaise séparation')


def check_liquids(m):
    """Contrôle les liquides d'un modèle ; rend les débits volumiques (léger, lourd)."""
    positive(m_dot_light=m.m_dot_light, m_dot_heavy=m.m_dot_heavy, rho_light=m.rho_light, rho_heavy=m.rho_heavy,
             mu_light=m.mu_light, mu_heavy=m.mu_heavy, d_drop=m.d_drop, u_max=m.u_max)
    if m.rho_light >= m.rho_heavy:
        raise SeparationError('la phase légère doit être moins dense que la lourde (%g et %g kg/m3)'
                              % (m.rho_light, m.rho_heavy))
    one_of('orientation', m.orientation, ('vertical', 'horizontal'))
    one_of('critère', m.criterion, ('trajet', 'aire_interface'))
    one_of('phase dispersée', m.dispersed, DISPERSED)
    one_of('loi de traînée', m.drag_law, tuple(RE_DROP_MAX))
    return m.m_dot_light / m.rho_light, m.m_dot_heavy / m.rho_heavy


def crossed_layers(dispersed, psi):
    """Couches que la phase dispersée doit traverser."""
    phase = dispersed_phase(psi) if dispersed == 'auto' else dispersed
    return phase, {'legere': ('heavy',), 'lourde': ('light',), 'les_deux': ('heavy', 'light')}[phase]


class Object:
    INTERFACE = {
        'titre': 'Séparateur huile / eau gravitaire', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'm_dot_light', 'l': 'Débit de la phase légère (huile)', 'u': 'kg/s', 'defaut': None},
            {'k': 'm_dot_heavy', 'l': 'Débit de la phase lourde (eau)', 'u': 'kg/s', 'defaut': None},
            {'k': 'rho_light', 'l': 'Masse volumique de la phase légère', 'u': 'kg/m3', 'defaut': None},
            {'k': 'rho_heavy', 'l': 'Masse volumique de la phase lourde', 'u': 'kg/m3', 'defaut': None},
            {'k': 'mu_light', 'l': 'Viscosité de la phase légère', 'u': 'Pa.s', 'defaut': None},
            {'k': 'mu_heavy', 'l': 'Viscosité de la phase lourde', 'u': 'Pa.s', 'defaut': None},
            {'k': 'D', 'l': 'Diamètre de la cuve', 'u': 'm', 'defaut': None},
            {'k': 'L', 'l': 'Longueur utile (horizontal)', 'u': 'm', 'defaut': None},
            {'k': 'z_light', 'l': 'Déversoir de la phase légère (horizontal : vide = sommet)', 'u': 'm', 'defaut': None},
            {'k': 'z_heavy', 'l': 'Déversoir de la phase lourde (vide = interface imposée)', 'u': 'm', 'defaut': None},
            {'k': 'z_interface', 'l': "Hauteur de l'interface (vide = déduite des déversoirs)", 'u': 'm', 'defaut': None},
            {'k': 'd_drop', 'l': 'Goutte à séparer', 'u': 'm', 'defaut': 0.00015},
            {'k': 'u_max', 'l': 'Plafond de la vitesse de décantation', 'u': 'm/s', 'defaut': 0.004}],
        'choix': [
            {'k': 'orientation', 'l': 'Cuve', 'options': ['vertical', 'horizontal'], 'defaut': 'vertical'},
            {'k': 'criterion', 'l': 'Critère (horizontal)', 'options': ['trajet', 'aire_interface'],
             'defaut': 'trajet'},
            {'k': 'dispersed', 'l': 'Phase dispersée', 'options': ['auto', 'legere', 'lourde', 'les_deux'],
             'defaut': 'auto'},
            {'k': 'drag_law', 'l': 'Loi de traînée des gouttes', 'options': ['stokes', 'schiller_naumann'],
             'defaut': 'stokes'}],
        'resultats': [
            {'k': 'd_min_light', 'l': 'Plus petite goutte légère séparée', 'u': 'm'},
            {'k': 'd_min_heavy', 'l': 'Plus petite goutte lourde séparée', 'u': 'm'},
            {'k': 'load', 'l': 'Part de la capacité utilisée', 'u': ''},
            {'k': 'Q_max', 'l': 'Débit total admissible', 'u': 'm3/s'},
            {'k': 'u_drop_light', 'l': 'Vitesse de montée de la goutte légère', 'u': 'm/s'},
            {'k': 'u_drop_heavy', 'l': 'Vitesse de chute de la goutte lourde', 'u': 'm/s'},
            {'k': 'z_i', 'l': "Hauteur de l'interface", 'u': 'm'},
            {'k': 'z_weir_heavy', 'l': 'Hauteur du déversoir lourd', 'u': 'm'},
            {'k': 'A_interface', 'l': "Aire de l'interface", 'u': 'm2'},
            {'k': 't_heavy', 'l': 'Temps de séjour de la phase lourde', 'u': 's'},
            {'k': 't_light', 'l': 'Temps de séjour de la phase légère', 'u': 's'},
            {'k': 'psi', 'l': 'Critère de phase dispersée', 'u': ''},
            {'k': 'dispersed_used', 'l': 'Phase dispersée retenue', 'u': ''},
            {'k': 'Re_heavy', 'l': 'Reynolds de la couche lourde (horizontal)', 'u': ''},
            {'k': 'Re_light', 'l': 'Reynolds de la couche légère (horizontal)', 'u': ''},
            {'k': 'quality', 'l': "Appréciation de l'écoulement (horizontal)", 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.m_dot_light = self.m_dot_heavy = self.rho_light = self.rho_heavy = None
        self.mu_light = self.mu_heavy = self.D = self.L = None
        self.z_light = self.z_heavy = self.z_interface = None
        self.d_drop, self.u_max = 150e-6, 4e-3
        self.orientation, self.criterion, self.dispersed = 'vertical', 'trajet', 'auto'
        self.drag_law = 'stokes'
        clear_results(self)

    def _levels(self):
        """(niveau du liquide dans la cuve, interface, déversoir lourd ou None)."""
        horizontal = self.orientation == 'horizontal'
        if not horizontal or self.z_light is not None:
            positive(z_light=self.z_light)
        if horizontal and self.z_light is not None and self.z_light < self.D:
            raise SeparationError('ballon horizontal supposé plein : déversoir léger (%g m) sous le sommet (%g m)'
                                  % (self.z_light, self.D))
        level = self.D if horizontal else self.z_light
        if (self.z_interface is None) == (self.z_heavy is None):
            raise SeparationError("donner soit la hauteur de l'interface, soit celle du déversoir lourd")
        r = self.rho_light / self.rho_heavy
        if self.z_interface is not None:
            z, weir = self.z_interface, None
            if self.z_light is not None:
                weir = (self.z_light - z) * r + z
        else:
            positive(z_light=self.z_light, z_heavy=self.z_heavy)
            weir = self.z_heavy
            z = (weir - self.z_light * r) / (1 - r)
        if not 0 < z < level:
            raise SeparationError("interface à %.3g m, hors du liquide (0 à %.3g m) : une phase sort par le "
                                  "déversoir de l'autre" % (z, level))
        return level, z, weir

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        Q_l, Q_h = check_liquids(self)
        positive(D=self.D)
        if self.orientation == 'horizontal':
            positive(L=self.L)
        level, z, weir = self._levels()
        Q = {'heavy': Q_h, 'light': Q_l}
        fluid = {'heavy': (self.rho_heavy, self.mu_heavy), 'light': (self.rho_light, self.mu_light)}
        Re, quality = {'heavy': None, 'light': None}, None
        psi = dispersion_factor(Q_l, Q_h, self.rho_light, self.rho_heavy, self.mu_light, self.mu_heavy)
        phase, crossed = crossed_layers(self.dispersed, psi)
        if self.orientation == 'vertical':
            A = math.pi * self.D ** 2 / 4
            u = {k: Q[k] / A for k in Q}
            volume = {'heavy': A * z, 'light': A * (level - z)}
        else:
            section, w = layers(self.D, z)
            A = w * self.L
            u = {k: Q[k] / A if self.criterion == 'aire_interface' else h * Q[k] / (S * self.L)
                 for k, (h, S, _) in section.items()}
            volume = {k: S * self.L for k, (_, S, _) in section.items()}
            Re = {k: Dh * Q[k] / S * fluid[k][0] / fluid[k][1] for k, (_, S, Dh) in section.items()}
            quality = flow_quality(max(Re[k] for k in crossed))
        delta = self.rho_heavy - self.rho_light
        d_min, u_drop = {}, {}
        for k, (rho, mu) in fluid.items():
            d_min[k] = separated_drop(u[k], delta, rho, mu, self.drag_law)
            u_drop[k] = design_velocity(self.d_drop, delta, rho, mu, self.u_max, self.drag_law)
        load = max(u[k] / u_drop[k] for k in crossed)
        self.d_min_light, self.d_min_heavy = d_min['heavy'], d_min['light']
        self.u_drop_light, self.u_drop_heavy = u_drop['heavy'], u_drop['light']
        self.load, self.Q_max = load, (Q_l + Q_h) / load
        self.z_i, self.z_weir_heavy, self.A_interface = z, weir, A
        self.t_heavy, self.t_light = volume['heavy'] / Q_h, volume['light'] / Q_l
        self.psi, self.dispersed_used = psi, phase
        self.Re_heavy, self.Re_light, self.quality = Re['heavy'], Re['light'], quality
        self.df = build_df(self, {
            'Phase dispersée': phase, 'Goutte légère séparée (µm)': 1e6 * self.d_min_light,
            'Goutte lourde séparée (µm)': 1e6 * self.d_min_heavy, 'Taux de charge': load,
            'Débit admissible (m3/h)': 3600 * self.Q_max, 'Interface (m)': z, 'Déversoir lourd (m)': weir,
            'Séjour phase lourde (min)': self.t_heavy / 60, 'Séjour phase légère (min)': self.t_light / 60})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('towler_sinnott_2022', section='16.4.1', page='605 à 608', note='éq. 16.8 à 16.10, Example 16.4'),
            cite('couper_2010', section='18.3', page='642 à 644', note='éq. 18.2 à 18.5, Example 18.1'),
            cite('coulson_richardson_vol2_2002', section='3.3', page='150 et 151', note='éq. 3.9, table 3.1')]
