# -*- coding: utf-8 -*-
"""Conduites enterrées (réseau de chaleur ou de froid) : pertes linéiques, températures, chute le long du parcours.

Quatre classes (COMPORTEMENT : la géométrie et les matériaux sont donnés) :

    ``Object``           une conduite, nue ou calorifugée
    ``BuriedPipePair``   deux conduites voisines (aller et retour), avec leur influence mutuelle
    ``BuriedTrench``     une ou deux conduites dans un caniveau rectangulaire, ou dans un fourreau commun
    ``SoilTemperature``  température du sol non perturbé à une profondeur (maximum, minimum, jour de l'année)

MÉTHODE. Résistances par mètre de conduite, régime permanent :

    couche        R = ln(re/ri)/(2 pi k)                              ``ht.R_cylinder``
    lame d'air    Ra = 1/(17 x 2 pi roi), roi : rayon intérieur de la lame        éq. (9)
    sol           Rs = acosh(d/ro)/(2 pi ks), formule EXACTE          ``ht.S_isothermal_pipe_to_plane``
    voisinage     P = ln{[(d1+d2)^2 + a^2]/[(d1-d2)^2 + a^2]}/(4 pi ks)           éq. (20)
    caniveau      Rts = ln[3,5 d/(bo^0,75 ao^0,25)]/{ks [ao/(2 bo) + 5,7]}, ao > bo   éq. (27)
                  Rw = xw/[2 kw (a + b)]                              éq. (26)
    film en surface du sol (option) : d augmentée de ks/h             éq. (5)
    sol           T = Tm + A exp(-x) sin[2 pi (t - t0)/365 - x],  x = z racine[pi/(365 alpha)]   éq. (1) et (4)

Deux conduites : T1 - Ts = Rt1 q1 + P q2 et T2 - Ts = P q1 + Rt2 q2. Ce système EST les éq. (18) à (25), sans
leur division par zéro quand une conduite est à la température du sol. Même forme pour le caniveau, où P est la
résistance commune côté sol. ``ht.S_isothermal_pipe_to_isothermal_pipe`` ne convient pas : milieu infini, sans surface.

COUCHES (``layers``), de l'intérieur vers le sol, au choix :
    texte   « épaisseur_mm|k ; ... », k en W/(m.K) ; « 0,045@100/0,052@150 » : k selon la température moyenne de
            la couche (°C), interpolé, JAMAIS extrapolé ; « air » : lame d'air ; « neglige » : résistance nulle
    liste   [(épaisseur_m, k)], k : nombre, [(T, k), ...], 'air' ou None (négligée)
``D`` est le diamètre de la surface qui est à la température du fluide : diamètre extérieur du tube si sa paroi est
négligée, diamètre intérieur si la paroi est la première couche.

RÉSULTATS. ``q`` : perte linéique aux températures d'ENTRÉE des fluides (positive : perte ; négative : gain).
``Q`` : perte sur la longueur ``L``. Port d'entrée alimenté : la température du fluide évolue, Q est l'intégrale
exacte (exponentielle, ou exponentielle de matrice pour deux conduites) et le port de sortie est calculé. Sinon la
température est uniforme et Q = q L.

SOURCES (``references()``) : ASHRAE Handbook HVAC Systems and Equipment 2024 (SI), ch. 12, p. 12.17 à 12.26 ;
ASHRAE District Cooling Guide 2013, ch. 4, p. 4.23 à 4.41. Les numéros d'équation sont ceux du Handbook 2024.

VALIDATION : test/Reference/test_vb141_buried_pipe.py (calculé / publié)
    Guide 2013, Example 4.3, p. 4.30 (PVC 3 in nu)        : q -18,9 / -19 Btu/(h.ft)
    Guide 2013, Example 4.4, p. 4.31 (même, 1 in de PUR)  : R 6,00 / 5,98 ; q -2,50 / -2,5
    Guide 2013, Example 4.5, p. 4.33 (deux conduites 42 in) : q -31,6 et -19,0 / -31,1 et -18,6 (écart 1,5 et 2 % :
        la source arrondit les rayons et trouve Ri 1,07 au lieu de 1,049) ; nues, p. 4.36 : 153 et 56 / 153 et 56
    Guide 2013, Example 4.6, p. 4.36 à 4.38 : sol 89,6 / 89,6 °F ; q -61,7 / -60,5 (même arrondi) ; nues -255,5 / -257
    Guide 2013, Example 4.7, p. 4.39 à 4.41 : q -86,6 et -46,7 / -86,5 et -46,7 ; isolées -6,88 et -4,83 / -6,9 et -4,8.
        Chute sur 1000 ft : 4,13 / 4,32 °F nue, 0,341 / 0,35 isolée ; la source garde le flux d'entrée sur toute la longueur
    Handbook 2024 (SI), Example 3 : q -16,7 / -17 W/m ; Example 4 : R 3,85 / 3,85 ; Example 5 (lame d'air, k(T)) :
        78,0 / 78,1 W/m ; Example 6 (deux isolants) : 49,5 / 49,5 W/m, faces 160 et 104 / 160 et 104 °C
    Handbook 2024, Example 7, tables 10 et 11 : rejouées avec les données d'origine de l'édition 2016 (I-P, Example 6,
        p. 12.20) : 9 lignes, q à 1,3 % près, mousse et gaine à 1,8 °F près. L'édition SI arrondit la conduite à 200 °C
        (400 °F = 204,4 °C) : avec ses données arrondies, q est inférieur de 2,5 à 5 % à sa table.
    Handbook 2024, Example 8 (fourreau commun) : 76,4 / 76,5 W/m ; Example 9 : 25,7 et 11,6 / 25,7 et 11,5 W/m (la page
        imprime 211,5, coquille) ; Example 10 (caniveau) : 79,2 / 79,3 W/m ; Example 11 (dalle au niveau du sol) :
        84,2 / 84,0 W/m (la source compte la paroi dans le sol) ; Example 13 : 6 isolants, q à 0,5 % près
    Handbook 2016 (I-P), Example 2, p. 12.18 : -18,9 / -19 ; Example 3 : R 6,54 / 6,54
    Thirumaleshwar 2013, Prob. 1H.2, p. 389 : 859,9 / 840,8 W, +2,3 %. L'ouvrage emploie ln(4z/D) à z = 1,33 D, sous
        la limite z > 1,5 D qu'il imprime lui-même ; la formule exacte est gardée.
    Çengel et Ghajar 2015, Example 3-15, p. 195 (conduite nue de 10 cm à 80 °C, axe à 50 cm, sol à 10 °C, 30 m ;
        test/Reference/test_vb179_conduite_enterree_cengel.py, VB179) : 3 967,4 / 3 963 W, + 0,11 %. ÉCART CONNU :
        l'ouvrage emploie ln(4z/D) (Table 3-7) et arrondit S à 62,9 m ; formule exacte 62,97 m (+ 0,08 % à z = 5 D,
        + 1,6 % à z = 1,5 D). Example 3-16 (deux tubes dans un massif infini) : hors du domaine des classes.

LIMITES
    * Régime permanent, sol homogène ; ni gel, ni eau souterraine, ni inertie du sol.
    * Film intérieur du fluide négligé, comme dans la source.
    * d > ro exigé. La source annonce d/ro > 2 pour sa formule exacte ; celle-ci reste exacte en deçà.
    * Deux conduites : superposition de sources linéaires, sans critère de distance dans la source. Erreur sur la
      résistance du SOL de deux tubes nus de même diamètre et de températures opposées, loin de la surface
      (comparée à ``ht``) : +32 % pour un entraxe de 2,5 rayons, +5 % pour 4, +2 % pour 6. ``spacing_ratio``
      publie l'entraxe rapporté au rayon moyen ; l'isolant réduit cet effet.
    * Caniveau : air de température uniforme ; largeur extérieure > hauteur extérieure, sinon refus.
    * k selon T et R sont évalués à la section d'entrée puis gardés sur toute la longueur.
    * Perte de charge imposée (``P_drop``), à calculer avec Hydraulic.StraightPipe. Changement de phase refusé.
    * Ports, film de surface (éq. 5) et film de paroi du caniveau (éq. 28) : aucun cas publié chiffré ; vérifiés
      seulement par bilan et par cas limites.
"""
import math

import numpy as np
from ht.conduction import R_cylinder, S_isothermal_pipe_to_plane

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

#: Coefficient d'échange d'une lame d'air, rapporté à la surface extérieure de l'isolant (éq. 9), W/(m2.K)
H_AIR_SPACE = 17.0
#: Chaleur massique du sol sec et de l'eau (éq. 3), J/(kg.K)
CP_DRY_SOIL, CP_WATER = 730.0, 4180.0
YEAR = 365.0            # jours
DAY = 86400.0           # s


class BuriedPipeError(ValueError):
    """Donnée impossible ou cas non traité par la source."""


def _positive(**values):
    for name, v in values.items():
        if v is None or not 0 < v < math.inf:
            raise BuriedPipeError('%s : valeur > 0 exigée (reçu %r)' % (name, v))


def _temperature(**values):
    for name, v in values.items():
        if v is None or not -273.15 < v < math.inf:
            raise BuriedPipeError('%s : température en °C exigée (reçu %r)' % (name, v))


# ------------------------------------------------------------------ résistances
def soil_resistance(d, ro, k_soil):
    """Résistance du sol autour d'un cylindre de rayon ro, axe à la profondeur d (m.K/W)."""
    _positive(d=d, ro=ro, k_soil=k_soil)
    if d <= ro:
        raise BuriedPipeError('profondeur de l\'axe %.3f m <= rayon extérieur %.3f m : conduite non enterrée' % (d, ro))
    return 1.0 / (k_soil * S_isothermal_pipe_to_plane(2 * ro, d))


def mutual_resistance(d1, d2, a, k_soil):
    """Résistance d'influence P entre deux conduites (éq. 20), a : entraxe horizontal."""
    _positive(d1=d1, d2=d2, k_soil=k_soil)
    return math.log(((d1 + d2) ** 2 + a ** 2) / ((d1 - d2) ** 2 + a ** 2)) / (4 * math.pi * k_soil)


def trench_soil_resistance(d, width_out, height_out, k_soil):
    """Résistance du sol autour d'un caniveau (éq. 27), d : profondeur du centre."""
    _positive(d=d, width_out=width_out, height_out=height_out, k_soil=k_soil)
    if width_out <= height_out:
        raise BuriedPipeError('caniveau : largeur extérieure %.3f m <= hauteur extérieure %.3f m, hors de '
                              'l\'éq. (27)' % (width_out, height_out))
    if d < height_out / 2 * (1 - 1e-9):
        raise BuriedPipeError('caniveau : centre à %.3f m, le dessus dépasse le sol (hauteur extérieure %.3f m)'
                              % (d, height_out))
    return (math.log(3.5 * d / (height_out ** 0.75 * width_out ** 0.25))
            / (k_soil * (width_out / (2 * height_out) + 5.7)))


def parse_layers(layers):
    """Couches normalisées [(épaisseur m, k)] ; formats dans l'en-tête du module."""
    if layers is None:
        return []
    if not isinstance(layers, str):
        out = [tuple(c) for c in layers]
    else:
        def number(s):
            return float(s.strip().replace(',', '.'))
        out = []
        for raw in filter(str.strip, layers.replace('\n', ';').split(';')):
            try:
                e, k = raw.split('|')
                k = k.strip()
                if k.lower() in ('neglige', 'négligé', 'négligée'):
                    k = None
                elif k.lower() == 'air':
                    k = 'air'
                elif '@' in k:
                    k = [tuple(number(x) for x in p.split('@'))[::-1] for p in k.split('/')]
                else:
                    k = number(k)
                out.append((number(e) / 1000, k))
            except ValueError:
                raise BuriedPipeError('couche illisible : %r (attendu « épaisseur_mm|k »)' % raw) from None
    for c in out:
        if len(c) != 2 or not isinstance(c[0], (int, float)) or not 0 <= c[0] < math.inf:
            raise BuriedPipeError('couche %r : (épaisseur >= 0, k) attendu' % (c,))
        k = c[1]
        if k is None or k == 'air':
            continue
        if isinstance(k, (list, tuple)):
            T = [p[0] for p in k]
            if len(k) < 2 or any(b <= a for a, b in zip(T, T[1:])):
                raise BuriedPipeError('couche %r : table (T, k) croissante d\'au moins 2 points attendue' % (c,))
            _positive(**{'k à %g °C' % t: v for t, v in k})
        else:
            _positive(**{'k de la couche': k})
    return out


def _conductivity(k, T):
    if not isinstance(k, (list, tuple)):
        return k
    if not k[0][0] <= T <= k[-1][0]:
        raise BuriedPipeError('température moyenne de couche %.1f °C hors de la table k(T) donnée de %g à %g °C'
                              % (T, k[0][0], k[-1][0]))
    return float(np.interp(T, [p[0] for p in k], [p[1] for p in k]))


def outer_radius(D, layers):
    """Rayon extérieur de la conduite avec ses couches."""
    return D / 2 + sum(e for e, _ in layers)


def layer_resistances(D, layers, T_mean):
    """Résistance de chaque couche (m.K/W), k pris à sa température moyenne ``T_mean[i]``."""
    r, out = D / 2, []
    for (e, k), T in zip(layers, T_mean):
        if e == 0 or k is None:
            out.append(0.0)
        elif k == 'air':
            out.append(1 / (H_AIR_SPACE * 2 * math.pi * r))
        else:
            out.append(R_cylinder(2 * r, 2 * (r + e), _conductivity(k, T), 1.0))
        r += e
    return out


def solve_section(pipes, R_ext, T_soil):
    """Flux linéiques d'une section : ``pipes`` = [(T_fluide, D, couches)], ``R_ext`` : matrice hors des couches.

    Retourne (q, résistances des couches, températures aux faces, matrice totale). Itère seulement si un k
    dépend de la température ; l'écart sur q est mesuré et l'absence de convergence est refusée.
    """
    n = len(pipes)
    dT = np.array([p[0] - T_soil for p in pipes])
    variable = any(isinstance(k, (list, tuple)) for p in pipes for _, k in p[2])
    # départ : milieu de chaque table
    T_mean = [[(k[0][0] + k[-1][0]) / 2 if isinstance(k, (list, tuple)) else T for _, k in lay]
              for T, _, lay in pipes]
    q_old = None
    for _ in range(200):
        R = [layer_resistances(D, lay, Tm) for (_, D, lay), Tm in zip(pipes, T_mean)]
        M = np.array(R_ext, dtype=float) + np.diag([sum(r) for r in R])
        q = np.linalg.solve(M, dT)
        faces = [[float(pipes[i][0] - q[i] * sum(R[i][:j])) for j in range(len(R[i]) + 1)] for i in range(n)]
        if not variable or (q_old is not None and np.max(np.abs(q - q_old)) <= 1e-10 * max(1.0, np.max(np.abs(q)))):
            return [float(x) for x in q], [[float(x) for x in r] for r in R], faces, M
        q_old = q
        T_mean = []
        for (_, _, lay), f in zip(pipes, faces):
            means = []
            for (_, k), a, b in zip(lay, f, f[1:]):
                T = (a + b) / 2
                # la borne n'agit que pendant l'itération : la solution finale est contrôlée ci-dessous
                means.append(min(max(T, k[0][0]), k[-1][0]) if isinstance(k, (list, tuple)) else T)
            T_mean.append(means)
    raise BuriedPipeError('k(T) : pas de convergence en 200 itérations')


def _check_tables(pipes, faces):
    """Refuse une solution dont la température moyenne d'une couche sort de sa table k(T)."""
    for (_, _, lay), f in zip(pipes, faces):
        for (e, k), a, b in zip(lay, f, f[1:]):
            if e > 0:
                _conductivity(k, (a + b) / 2)


# ------------------------------------------------------------------ fluides
def _inlet_temperature(port, name):
    """Température (°C) d'un port alimenté ; None s'il ne l'est pas."""
    if port.F is None and port.h is None:
        return None
    if port.F is None or not port.F > 0 or port.P is None or port.h is None:
        raise BuriedPipeError('%s : débit > 0, pression et enthalpie exigés' % name)
    if port.composition:
        raise BuriedPipeError('%s : mélange à composition non traité' % name)
    T = port.propriete('T', 'P', port.P, 'H', port.h)
    try:
        single_phase = abs(port.propriete('H', 'P', port.P, 'T', T) - port.h) <= 1 + 1e-5 * abs(port.h)
    except ValueError:
        single_phase = False
    if not single_phase:
        raise BuriedPipeError('%s : fluide diphasique, condensation ou évaporation en ligne non traitée' % name)
    return T - 273.15


def _mean_cp(port, T_in, T_out, name):
    """Chaleur massique moyenne entre T_in et T_out (°C) à la pression d'entrée."""
    try:
        T_sat = port.propriete('T', 'P', port.P, 'Q', 0) - 273.15
    except ValueError:
        T_sat = None                         # fluide incompressible ou supercritique
    if T_sat is not None and min(T_in, T_out) < T_sat < max(T_in, T_out):
        raise BuriedPipeError('%s : le fluide atteint sa saturation (%.1f °C) en ligne, non traité' % (name, T_sat))
    try:
        if abs(T_out - T_in) < 1e-3:
            return port.propriete('C', 'P', port.P, 'T', T_in + 273.15)
        return (port.h - port.propriete('H', 'P', port.P, 'T', T_out + 273.15)) / (T_in - T_out)
    except ValueError as e:
        raise BuriedPipeError('%s : état à %.1f °C hors du domaine du fluide (gel ?) : %s' % (name, T_out, e)) from e


def outlet_temperatures(T_in, C, M, L, T_soil, counterflow=False):
    """Températures de sortie : C dT/dx = -M^-1 (T - Ts), C en W/K, seconde conduite inversée si contre-courant."""
    from scipy.linalg import expm
    theta = np.array(T_in) - T_soil
    if len(theta) == 1:
        return [T_soil + float(theta[0]) * math.exp(-L / (C[0] * M[0][0]))]
    sign = np.array([1.0, -1.0 if counterflow else 1.0])
    A = -np.linalg.inv(M) * (sign / np.array(C))[:, None] * L
    if np.max(np.abs(A)) > 300:
        raise BuriedPipeError('longueur trop grande pour ces débits : les fluides sont à l\'équilibre du sol')
    E = expm(A)
    if not counterflow:
        out = E @ theta
        return [T_soil + float(x) for x in out]
    start2 = (theta[1] - E[1, 0] * theta[0]) / E[1, 1]      # conduite 2 : entrée en x = L, sortie en x = 0
    return [T_soil + float(E[0, 0] * theta[0] + E[0, 1] * start2), T_soil + float(start2)]


class _BuriedBase:
    """Calcul commun : ``_section()`` donne (suffixes des conduites, matrice extérieure)."""

    def _fluid_temperature(self, s):
        port, T = getattr(self, 'Inlet' + s), getattr(self, 'T_fluid' + s)
        T_port = _inlet_temperature(port, 'Inlet' + s)
        if T_port is not None and T is not None:
            raise BuriedPipeError('T_fluid%s et Inlet%s donnés ensemble : garder une seule température' % (s, s))
        T = T if T_port is None else T_port
        _temperature(**{'T_fluid' + s: T})
        return T, T_port is not None

    def _run(self, suffixes, layers, R_ext, counterflow=False):
        _temperature(T_soil=self.T_soil)
        _positive(L=self.L)
        given = [self._fluid_temperature(s) for s in suffixes]
        fed = [g[1] for g in given]
        if any(fed) and not all(fed):
            raise BuriedPipeError('un seul des deux ports est alimenté : alimenter les deux, ou aucun')
        T_in = [g[0] for g in given]
        pipes = [(T, getattr(self, 'D' + s), lay) for T, s, lay in zip(T_in, suffixes, layers)]
        q, R, faces, M = solve_section(pipes, R_ext, self.T_soil)
        _check_tables(pipes, faces)
        if all(fed):
            T_out, Q = self._along(suffixes, T_in, M, counterflow)
        else:
            T_out, Q = [None] * len(q), [x * self.L for x in q]
        rows = {}
        for i, s in enumerate(suffixes):
            for k, v in (('q', q[i]), ('Q', Q[i]), ('T_out', T_out[i]), ('R_layers', sum(R[i])),
                         ('layer_R', R[i]), ('T_faces', faces[i]), ('T_surface', faces[i][-1])):
                setattr(self, k + s, v)
            n = ' ' + s if s else ''
            rows['Perte linéique%s (W/m)' % n] = q[i]
            rows['Perte sur la longueur%s (W)' % n] = Q[i]
            rows['Température de sortie%s (°C)' % n] = T_out[i]
            for j, r in enumerate(R[i]):
                rows['Couche %d%s : résistance (m.K/W)' % (j + 1, n)] = r
                rows['Couche %d%s : face extérieure (°C)' % (j + 1, n)] = faces[i][j + 1]
            rows['Surface extérieure%s (°C)' % n] = faces[i][-1]
        return rows

    def _along(self, suffixes, T_in, M, counterflow):
        inlets = [getattr(self, 'Inlet' + s) for s in suffixes]
        drops = [getattr(self, 'P_drop' + s) for s in suffixes]
        for s, p, dp in zip(suffixes, inlets, drops):
            if dp is None or not 0 <= dp < p.P:
                raise BuriedPipeError('P_drop%s : perte de charge de 0 à %.0f Pa exigée (reçu %r)' % (s, p.P, dp))
        T_out = list(T_in)
        for _ in range(100):
            C = [p.F * _mean_cp(p, a, b, 'Inlet' + s) for p, a, b, s in zip(inlets, T_in, T_out, suffixes)]
            new = outlet_temperatures(T_in, C, M, self.L, self.T_soil, counterflow)
            gap = max(abs(a - b) for a, b in zip(new, T_out))
            T_out = new
            if gap < 1e-8:
                break
        else:
            raise BuriedPipeError('températures de sortie : pas de convergence en 100 itérations')
        Q = [c * (a - b) for c, a, b in zip(C, T_in, T_out)]
        out = []
        for s, p, dp, x in zip(suffixes, inlets, drops, Q):
            o = getattr(self, 'Outlet' + s)
            o.fluid, o.h, o.F, o.P = p.fluid, p.h - x / p.F, p.F, p.P - dp
            o.calculate_properties()
            out.append(o.propriete('T', 'P', o.P, 'H', o.h) - 273.15)
        return out, Q

    def _depth(self, d, name):
        """Profondeur de calcul : augmentée de k/h si un film est donné en surface (éq. 5)."""
        _positive(**{name: d, 'k_soil': self.k_soil})
        if self.h_surface is None:
            return d
        _positive(h_surface=self.h_surface)
        return d + self.k_soil / self.h_surface


class Object(_BuriedBase):
    """Conduite enterrée seule, nue ou calorifugée."""

    INTERFACE = {
        'titre': 'Conduite enterrée', 'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'T_fluid', 'l': "Température du fluide (vide : celle du port d'entrée)", 'u': '°C', 'defaut': None},
            {'k': 'D', 'l': 'Diamètre de la surface à la température du fluide', 'u': 'm', 'defaut': None},
            {'k': 'layers', 'l': 'Couches vers le sol : épaisseur_mm|k ; ...', 'u': '', 'defaut': ''},
            {'k': 'depth', 'l': "Profondeur de l'axe", 'u': 'm', 'defaut': None},
            {'k': 'k_soil', 'l': 'Conductivité du sol', 'u': 'W/(m.K)', 'defaut': None},
            {'k': 'T_soil', 'l': 'Température du sol non perturbé', 'u': '°C', 'defaut': None},
            {'k': 'h_surface', 'l': "Coefficient d'échange en surface du sol (vide : négligé)", 'u': 'W/(m2.K)',
             'defaut': None},
            {'k': 'L', 'l': 'Longueur', 'u': 'm', 'defaut': 1.0},
            {'k': 'P_drop', 'l': 'Perte de charge', 'u': 'Pa', 'defaut': 0.0}],
        'choix': [],
        'resultats': [
            {'k': 'q', 'l': "Perte linéique à la température d'entrée", 'u': 'W/m'},
            {'k': 'Q', 'l': 'Perte sur la longueur', 'u': 'W'},
            {'k': 'T_out', 'l': 'Température de sortie', 'u': '°C'},
            {'k': 'R_soil', 'l': 'Résistance du sol', 'u': 'm.K/W'},
            {'k': 'R_layers', 'l': 'Résistance des couches', 'u': 'm.K/W'},
            {'k': 'R_total', 'l': 'Résistance totale', 'u': 'm.K/W'},
            {'k': 'layer_R', 'l': 'Résistance de chaque couche', 'u': 'm.K/W'},
            {'k': 'T_faces', 'l': "Températures aux faces, de l'intérieur vers le sol", 'u': '°C'},
            {'k': 'T_surface', 'l': 'Température de la surface extérieure', 'u': '°C'}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet, self.Outlet = FluidPort(), FluidPort()
        self.T_fluid = self.D = self.depth = self.k_soil = self.T_soil = self.h_surface = None
        self.layers = ''
        self.L, self.P_drop = 1.0, 0.0
        clear_results(self)
        self.df = []

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        _positive(D=self.D)
        layers = parse_layers(self.layers)
        ro = outer_radius(self.D, layers)
        if self.depth is not None and self.depth <= ro:
            raise BuriedPipeError("depth = %.3f m : profondeur de l'axe <= rayon extérieur %.3f m" % (self.depth, ro))
        Rs = soil_resistance(self._depth(self.depth, 'depth'), ro, self.k_soil)
        rows = self._run([''], [layers], [[Rs]])
        self.R_soil, self.R_total = Rs, Rs + self.R_layers
        self.df = build_df(self, {'Résistance du sol (m.K/W)': Rs, 'Résistance totale (m.K/W)': self.R_total, **rows})


class BuriedPipePair(_BuriedBase):
    """Deux conduites enterrées voisines (aller et retour)."""

    INTERFACE = {
        'titre': 'Deux conduites enterrées (aller et retour)', 'entrees': ['Inlet1', 'Inlet2'],
        'sorties': ['Outlet1', 'Outlet2'],
        'parametres': [
            {'k': 'T_fluid1', 'l': "Température du fluide 1 (vide : port d'entrée)", 'u': '°C', 'defaut': None},
            {'k': 'T_fluid2', 'l': "Température du fluide 2 (vide : port d'entrée)", 'u': '°C', 'defaut': None},
            {'k': 'D1', 'l': 'Diamètre 1 à la température du fluide', 'u': 'm', 'defaut': None},
            {'k': 'D2', 'l': 'Diamètre 2 à la température du fluide', 'u': 'm', 'defaut': None},
            {'k': 'layers1', 'l': 'Couches 1 : épaisseur_mm|k ; ...', 'u': '', 'defaut': ''},
            {'k': 'layers2', 'l': 'Couches 2 : épaisseur_mm|k ; ...', 'u': '', 'defaut': ''},
            {'k': 'depth1', 'l': "Profondeur de l'axe 1", 'u': 'm', 'defaut': None},
            {'k': 'depth2', 'l': "Profondeur de l'axe 2", 'u': 'm', 'defaut': None},
            {'k': 'spacing', 'l': 'Entraxe horizontal', 'u': 'm', 'defaut': None},
            {'k': 'k_soil', 'l': 'Conductivité du sol', 'u': 'W/(m.K)', 'defaut': None},
            {'k': 'T_soil', 'l': 'Température du sol non perturbé', 'u': '°C', 'defaut': None},
            {'k': 'h_surface', 'l': "Coefficient d'échange en surface du sol (vide : négligé)", 'u': 'W/(m2.K)',
             'defaut': None},
            {'k': 'L', 'l': 'Longueur', 'u': 'm', 'defaut': 1.0},
            {'k': 'P_drop1', 'l': 'Perte de charge 1', 'u': 'Pa', 'defaut': 0.0},
            {'k': 'P_drop2', 'l': 'Perte de charge 2', 'u': 'Pa', 'defaut': 0.0}],
        'choix': [{'k': 'flow', 'l': 'Sens des écoulements', 'options': ['contre_courant', 'co_courant'],
                   'defaut': 'contre_courant'}],
        'resultats': [
            {'k': 'q1', 'l': "Perte linéique 1 aux températures d'entrée", 'u': 'W/m'},
            {'k': 'q2', 'l': "Perte linéique 2 aux températures d'entrée", 'u': 'W/m'},
            {'k': 'q_total', 'l': 'Perte linéique des deux conduites', 'u': 'W/m'},
            {'k': 'Q1', 'l': 'Perte 1 sur la longueur', 'u': 'W'},
            {'k': 'Q2', 'l': 'Perte 2 sur la longueur', 'u': 'W'},
            {'k': 'T_out1', 'l': 'Température de sortie 1', 'u': '°C'},
            {'k': 'T_out2', 'l': 'Température de sortie 2', 'u': '°C'},
            {'k': 'R_soil1', 'l': 'Résistance du sol 1, conduite seule', 'u': 'm.K/W'},
            {'k': 'R_soil2', 'l': 'Résistance du sol 2, conduite seule', 'u': 'm.K/W'},
            {'k': 'R_layers1', 'l': 'Résistance des couches 1', 'u': 'm.K/W'},
            {'k': 'R_layers2', 'l': 'Résistance des couches 2', 'u': 'm.K/W'},
            {'k': 'R_mutual', 'l': "Résistance d'influence mutuelle", 'u': 'm.K/W'},
            {'k': 'R_effective1', 'l': 'Résistance effective 1', 'u': 'm.K/W'},
            {'k': 'R_effective2', 'l': 'Résistance effective 2', 'u': 'm.K/W'},
            {'k': 'layer_R1', 'l': 'Résistance de chaque couche 1', 'u': 'm.K/W'},
            {'k': 'layer_R2', 'l': 'Résistance de chaque couche 2', 'u': 'm.K/W'},
            {'k': 'T_faces1', 'l': 'Températures aux faces 1', 'u': '°C'},
            {'k': 'T_faces2', 'l': 'Températures aux faces 2', 'u': '°C'},
            {'k': 'T_surface1', 'l': 'Température de la surface extérieure 1', 'u': '°C'},
            {'k': 'T_surface2', 'l': 'Température de la surface extérieure 2', 'u': '°C'},
            {'k': 'spacing_ratio', 'l': 'Distance des axes / rayon extérieur moyen', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet1, self.Outlet1, self.Inlet2, self.Outlet2 = (FluidPort() for _ in range(4))
        self.T_fluid1 = self.T_fluid2 = self.D1 = self.D2 = self.depth1 = self.depth2 = None
        self.spacing = self.k_soil = self.T_soil = self.h_surface = None
        self.layers1 = self.layers2 = ''
        self.L, self.P_drop1, self.P_drop2 = 1.0, 0.0, 0.0
        self.flow = 'contre_courant'
        clear_results(self)
        self.df = []

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        _positive(D1=self.D1, D2=self.D2, depth1=self.depth1, depth2=self.depth2)
        if self.spacing is None or not 0 <= self.spacing < math.inf:
            raise BuriedPipeError('spacing : entraxe horizontal >= 0 exigé (reçu %r)' % (self.spacing,))
        if self.flow not in ('contre_courant', 'co_courant'):
            raise BuriedPipeError("flow : 'contre_courant' ou 'co_courant'")
        layers = [parse_layers(self.layers1), parse_layers(self.layers2)]
        r1, r2 = outer_radius(self.D1, layers[0]), outer_radius(self.D2, layers[1])
        for s, d, r in (('1', self.depth1, r1), ('2', self.depth2, r2)):
            if d <= r:
                raise BuriedPipeError("depth%s = %.3f m : profondeur de l'axe <= rayon extérieur %.3f m" % (s, d, r))
        distance = math.hypot(self.spacing, self.depth1 - self.depth2)
        if distance < r1 + r2:
            raise BuriedPipeError('conduites superposées : distance des axes %.3f m < somme des rayons %.3f m'
                                  % (distance, r1 + r2))
        d1, d2 = self._depth(self.depth1, 'depth1'), self._depth(self.depth2, 'depth2')
        Rs1, Rs2 = soil_resistance(d1, r1, self.k_soil), soil_resistance(d2, r2, self.k_soil)
        P = mutual_resistance(d1, d2, self.spacing, self.k_soil)
        rows = self._run(['1', '2'], layers, [[Rs1, P], [P, Rs2]], self.flow == 'contre_courant')
        self.R_soil1, self.R_soil2, self.R_mutual = Rs1, Rs2, P
        self.spacing_ratio = 2 * distance / (r1 + r2)
        self.q_total = self.q1 + self.q2
        # (T - Ts)/q ; sans objet pour un flux nul
        self.R_effective1 = (self.T_faces1[0] - self.T_soil) / self.q1 if self.q1 else None
        self.R_effective2 = (self.T_faces2[0] - self.T_soil) / self.q2 if self.q2 else None
        self.df = build_df(self, {'Résistance du sol 1 (m.K/W)': Rs1, 'Résistance du sol 2 (m.K/W)': Rs2,
                                  'Influence mutuelle (m.K/W)': P, 'Perte linéique totale (W/m)': self.q_total,
                                  **rows}, name='BuriedPipePair')


class BuriedTrench(_BuriedBase):
    """Une ou deux conduites dans un caniveau rectangulaire ou un fourreau circulaire enterré, plein d'air."""

    INTERFACE = {
        'titre': 'Conduites en caniveau ou en fourreau enterré', 'entrees': ['Inlet1', 'Inlet2'],
        'sorties': ['Outlet1', 'Outlet2'],
        'parametres': [
            {'k': 'T_fluid1', 'l': "Température du fluide 1 (vide : port d'entrée)", 'u': '°C', 'defaut': None},
            {'k': 'T_fluid2', 'l': "Température du fluide 2 (vide : port d'entrée)", 'u': '°C', 'defaut': None},
            {'k': 'D1', 'l': 'Diamètre 1 à la température du fluide', 'u': 'm', 'defaut': None},
            {'k': 'D2', 'l': 'Diamètre 2 (vide : une seule conduite)', 'u': 'm', 'defaut': None},
            {'k': 'layers1', 'l': 'Couches 1 : épaisseur_mm|k ; ...', 'u': '', 'defaut': ''},
            {'k': 'layers2', 'l': 'Couches 2 : épaisseur_mm|k ; ...', 'u': '', 'defaut': ''},
            {'k': 'depth', 'l': 'Profondeur du centre du caniveau ou du fourreau', 'u': 'm', 'defaut': None},
            {'k': 'width', 'l': 'Largeur intérieure (caniveau)', 'u': 'm', 'defaut': None},
            {'k': 'height', 'l': 'Hauteur intérieure (caniveau)', 'u': 'm', 'defaut': None},
            {'k': 'wall_thickness', 'l': 'Épaisseur des parois (caniveau)', 'u': 'm', 'defaut': None},
            {'k': 'k_wall', 'l': 'Conductivité des parois (caniveau)', 'u': 'W/(m.K)', 'defaut': None},
            {'k': 'h_wall', 'l': "Coefficient d'échange air/paroi (caniveau ; vide : négligé)", 'u': 'W/(m2.K)',
             'defaut': None},
            {'k': 'D_casing', 'l': 'Diamètre extérieur du fourreau', 'u': 'm', 'defaut': None},
            {'k': 'k_soil', 'l': 'Conductivité du sol', 'u': 'W/(m.K)', 'defaut': None},
            {'k': 'T_soil', 'l': 'Température du sol non perturbé', 'u': '°C', 'defaut': None},
            {'k': 'h_surface', 'l': "Coefficient d'échange en surface du sol (vide : négligé)", 'u': 'W/(m2.K)',
             'defaut': None},
            {'k': 'L', 'l': 'Longueur', 'u': 'm', 'defaut': 1.0},
            {'k': 'P_drop1', 'l': 'Perte de charge 1', 'u': 'Pa', 'defaut': 0.0},
            {'k': 'P_drop2', 'l': 'Perte de charge 2', 'u': 'Pa', 'defaut': 0.0}],
        'choix': [
            {'k': 'enclosure', 'l': 'Enveloppe', 'options': ['caniveau', 'fourreau'], 'defaut': 'caniveau'},
            {'k': 'flow', 'l': 'Sens des écoulements', 'options': ['contre_courant', 'co_courant'],
             'defaut': 'contre_courant'}],
        'resultats': [
            {'k': 'q1', 'l': "Perte linéique 1 aux températures d'entrée", 'u': 'W/m'},
            {'k': 'q2', 'l': "Perte linéique 2 aux températures d'entrée", 'u': 'W/m'},
            {'k': 'q_total', 'l': 'Perte linéique totale', 'u': 'W/m'},
            {'k': 'T_air', 'l': "Température de l'air du caniveau", 'u': '°C'},
            {'k': 'Q1', 'l': 'Perte 1 sur la longueur', 'u': 'W'},
            {'k': 'Q2', 'l': 'Perte 2 sur la longueur', 'u': 'W'},
            {'k': 'T_out1', 'l': 'Température de sortie 1', 'u': '°C'},
            {'k': 'T_out2', 'l': 'Température de sortie 2', 'u': '°C'},
            {'k': 'R_soil', 'l': 'Résistance du sol', 'u': 'm.K/W'},
            {'k': 'R_wall', 'l': 'Résistance des parois, film compris', 'u': 'm.K/W'},
            {'k': 'R_air1', 'l': "Résistance entre l'isolant 1 et l'air", 'u': 'm.K/W'},
            {'k': 'R_air2', 'l': "Résistance entre l'isolant 2 et l'air", 'u': 'm.K/W'},
            {'k': 'R_layers1', 'l': 'Résistance des couches 1', 'u': 'm.K/W'},
            {'k': 'R_layers2', 'l': 'Résistance des couches 2', 'u': 'm.K/W'},
            {'k': 'layer_R1', 'l': 'Résistance de chaque couche 1', 'u': 'm.K/W'},
            {'k': 'layer_R2', 'l': 'Résistance de chaque couche 2', 'u': 'm.K/W'},
            {'k': 'T_faces1', 'l': 'Températures aux faces 1', 'u': '°C'},
            {'k': 'T_faces2', 'l': 'Températures aux faces 2', 'u': '°C'},
            {'k': 'T_surface1', 'l': "Température de surface de l'isolant 1", 'u': '°C'},
            {'k': 'T_surface2', 'l': "Température de surface de l'isolant 2", 'u': '°C'}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet1, self.Outlet1, self.Inlet2, self.Outlet2 = (FluidPort() for _ in range(4))
        self.T_fluid1 = self.T_fluid2 = self.D1 = self.D2 = self.depth = None
        self.width = self.height = self.wall_thickness = self.k_wall = self.h_wall = self.D_casing = None
        self.k_soil = self.T_soil = self.h_surface = None
        self.layers1 = self.layers2 = ''
        self.L, self.P_drop1, self.P_drop2 = 1.0, 0.0, 0.0
        self.enclosure, self.flow = 'caniveau', 'contre_courant'
        clear_results(self)
        self.df = []

    def _trench(self, radii):
        """(résistance du sol, résistance des parois) du caniveau."""
        _positive(width=self.width, height=self.height, wall_thickness=self.wall_thickness, k_wall=self.k_wall)
        a, b, x, s = self.width, self.height, self.wall_thickness, sum(radii)
        if 2 * max(radii) > min(a, b) or (len(radii) == 2 and math.hypot(a - s, b - s) < s):
            raise BuriedPipeError('les conduites calorifugées ne tiennent pas dans le caniveau de %.3f x %.3f m' % (a, b))
        if self.depth < (b / 2 + x) * (1 - 1e-9):
            raise BuriedPipeError('depth = %.3f m : le dessus du caniveau dépasse le sol' % self.depth)
        Rw = x / (2 * self.k_wall * (a + b))
        if self.h_wall is not None:
            _positive(h_wall=self.h_wall)
            Rw += 1 / (2 * self.h_wall * (a + b))                       # éq. (28)
        return trench_soil_resistance(self._depth(self.depth, 'depth'), a + 2 * x, b + 2 * x, self.k_soil), Rw

    def _casing(self, radii):
        """(résistance du sol, 0) du fourreau ; sa paroi est négligée."""
        _positive(D_casing=self.D_casing)
        if 2 * sum(radii) > self.D_casing:
            raise BuriedPipeError('les conduites calorifugées ne tiennent pas dans le fourreau de %.3f m' % self.D_casing)
        if self.depth <= self.D_casing / 2:
            raise BuriedPipeError('depth = %.3f m : profondeur <= rayon du fourreau' % self.depth)
        return soil_resistance(self._depth(self.depth, 'depth'), self.D_casing / 2, self.k_soil), 0.0

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        _positive(D1=self.D1, depth=self.depth, k_soil=self.k_soil)
        if self.flow not in ('contre_courant', 'co_courant') or self.enclosure not in ('caniveau', 'fourreau'):
            raise BuriedPipeError("flow : 'contre_courant' ou 'co_courant' ; enclosure : 'caniveau' ou 'fourreau'")
        suffixes, layers = ['1'], [parse_layers(self.layers1)]
        if self.D2 is not None:
            _positive(D2=self.D2)
            suffixes.append('2')
            layers.append(parse_layers(self.layers2))
        elif self.T_fluid2 is not None or self.layers2 or self.Inlet2.F is not None:
            raise BuriedPipeError('D2 vide alors que la conduite 2 est décrite : donner D2 ou vider ses données')
        radii = [outer_radius(getattr(self, 'D' + s), lay) for s, lay in zip(suffixes, layers)]
        Rs, Rw = self._trench(radii) if self.enclosure == 'caniveau' else self._casing(radii)
        Ra = [1 / (H_AIR_SPACE * 2 * math.pi * r) for r in radii]
        rows = self._run(suffixes, layers, np.diag(Ra) + Rs + Rw, self.flow == 'contre_courant')
        self.R_soil, self.R_wall, self.R_air1 = Rs, Rw, Ra[0]
        self.R_air2 = Ra[1] if len(Ra) == 2 else None
        self.q_total = self.q1 + (self.q2 or 0.0)
        self.T_air = self.T_soil + self.q_total * (Rs + Rw)             # éq. (30)
        self.df = build_df(self, {'Résistance du sol (m.K/W)': Rs, 'Résistance des parois (m.K/W)': Rw,
                                  'Perte linéique totale (W/m)': self.q_total, "Température de l'air (°C)": self.T_air,
                                  **rows}, name='BuriedTrench')


# ------------------------------------------------------------------ sol
def soil_diffusivity(k_soil, rho_dry, moisture_pct, cp_dry=CP_DRY_SOIL):
    """Diffusivité du sol (m2/s), éq. (3) ; ``moisture_pct`` : teneur en eau en % de la masse sèche."""
    _positive(k_soil=k_soil, rho_dry=rho_dry, cp_dry=cp_dry)
    if moisture_pct is None or not 0 <= moisture_pct < math.inf:
        raise BuriedPipeError('moisture_pct : teneur en eau >= 0 exigée (reçu %r)' % (moisture_pct,))
    return k_soil / (rho_dry * (cp_dry + CP_WATER * moisture_pct / 100))


class SoilTemperature:
    """Température du sol non perturbé à la profondeur z."""

    INTERFACE = {
        'titre': 'Température du sol à une profondeur', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'depth', 'l': 'Profondeur', 'u': 'm', 'defaut': None},
            {'k': 'T_mean', 'l': 'Température moyenne annuelle en surface', 'u': '°C', 'defaut': None},
            {'k': 'amplitude', 'l': 'Amplitude annuelle en surface (moyenne à crête)', 'u': 'K', 'defaut': None},
            {'k': 'alpha', 'l': 'Diffusivité du sol (vide : calculée)', 'u': 'm2/s', 'defaut': None},
            {'k': 'k_soil', 'l': 'Conductivité du sol', 'u': 'W/(m.K)', 'defaut': None},
            {'k': 'rho_dry', 'l': 'Masse volumique du sol sec', 'u': 'kg/m3', 'defaut': None},
            {'k': 'moisture_pct', 'l': 'Teneur en eau (base sèche)', 'u': '%', 'defaut': None},
            {'k': 'day', 'l': "Jour de l'année (saison « jour »)", 'u': 'jour', 'defaut': None},
            {'k': 't_lag', 'l': 'Déphasage de la température de surface (saison « jour »)', 'u': 'jour',
             'defaut': None}],
        'choix': [{'k': 'season', 'l': 'Saison', 'options': ['maximum', 'minimum', 'jour'], 'defaut': 'maximum'}],
        'resultats': [
            {'k': 'T_soil', 'l': 'Température du sol à cette profondeur', 'u': '°C'},
            {'k': 'amplitude_z', 'l': 'Amplitude annuelle à cette profondeur', 'u': 'K'},
            {'k': 'alpha_used', 'l': 'Diffusivité employée', 'u': 'm2/s'}]}

    def __init__(self):
        self.Timestamp = None
        self.depth = self.T_mean = self.amplitude = self.alpha = None
        self.k_soil = self.rho_dry = self.moisture_pct = self.day = self.t_lag = None
        self.season = 'maximum'
        clear_results(self)
        self.df = []

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        _temperature(T_mean=self.T_mean)
        for name in ('depth', 'amplitude'):
            v = getattr(self, name)
            if v is None or not 0 <= v < math.inf:
                raise BuriedPipeError('%s : valeur >= 0 exigée (reçu %r)' % (name, v))
        if self.season not in ('maximum', 'minimum', 'jour'):
            raise BuriedPipeError("season : 'maximum', 'minimum' ou 'jour'")
        soil = (self.k_soil, self.rho_dry, self.moisture_pct)
        if self.alpha is None:
            alpha = soil_diffusivity(*soil)
        elif any(v is not None for v in soil):
            raise BuriedPipeError('alpha donnée en même temps que k_soil, rho_dry ou moisture_pct : choisir')
        else:
            _positive(alpha=self.alpha)
            alpha = self.alpha
        x = self.depth * math.sqrt(math.pi / (YEAR * DAY * alpha))
        amplitude = self.amplitude * math.exp(-x)
        wave = {'maximum': 1.0, 'minimum': -1.0}.get(self.season)
        if wave is None:
            if self.day is None or not 0 <= self.day <= YEAR + 1 or self.t_lag is None or not abs(self.t_lag) <= YEAR:
                raise BuriedPipeError('day de 0 à 366 et t_lag de -365 à 365 exigés (reçu %r et %r)'
                                      % (self.day, self.t_lag))
            wave = math.sin(2 * math.pi * (self.day - self.t_lag) / YEAR - x)
        T = self.T_mean + amplitude * wave
        _temperature(T_soil=T)
        self.T_soil, self.amplitude_z, self.alpha_used = T, amplitude, alpha
        self.df = build_df(self, {'Température du sol (°C)': T, 'Amplitude à cette profondeur (K)': amplitude,
                                  'Diffusivité (m2/s)': alpha}, name='SoilTemperature')


def references():
    from ThermodynamicCycles.References import cite
    return [cite('ashrae_hvac_systems_equipment_2024', chapter=12, section='éq. (1) à (32)', page='12.17 à 12.26',
                 note='Examples 3 à 11 et 13'),
            cite('ashrae_district_cooling_guide_2013', chapter=4, page='4.23 à 4.41', note='Examples 4.2 à 4.7')]
