# -*- coding: utf-8 -*-
"""transient -- coups de belier : regime transitoire des reseaux de liquide.

SOURCE PRIMAIRE (detenue, relue le 2026-09-24)
----------------------------------------------
M. Frelin, « Coups de bélier », Techniques de l'Ingenieur, traite Genie
mecanique, BM 4 176, 2002. Pages citees = pages IMPRIMEES « BM 4 176 - n ».

  * eq. (9), p.5   : dp = rho . a . dV              (surpression de Joukowsky)
  * eq. (13), p.5  : a^2 = epsilon / rho            (celerite du son, liquide)
  * eq. (40), p.9  : c = 1 / sqrt(rho . (Di/(e.E) + 1/epsilon))
                     celerite des ondes dans une conduite MINCE deformable
  * eq. (45)-(46), p.9-10 : droites de Bergeron  h - hi = -/+ c/(gA) (q - qi)
  * eq. (90)-(91), p.26   : equations caracteristiques AVEC frottement,
    perte de Darcy  dP/rho = Lambda.ds/(2.A^2.d) . q|q|  (eq. 88).
  * §5.6, p.21 : la charge ne peut descendre sous la pression de vapeur ; la
    colonne se rompt (cavitation) -- ce module ne modelise PAS la rupture de
    colonne : il la DETECTE et ARRETE le calcul (invariant n.2).

Validation : exemple resolu de la fermeture progressive d'une vanne,
§4.5 p.12-13 et §6.1 p.22-25 (tableaux 7 et 8, solution exacte par la
methode des caractéristiques) -- `test/Hydraulic/test_coup_de_belier.py`.

METHODE (caracteristiques, schema a maillage fixe)
--------------------------------------------------
Chaque conduite est decoupee en N troncons de longueur dx = c.dt. Le long de
C+ (ds/dt = +c) et C- (ds/dt = -c), l'integration de (90)-(91) donne, avec
B = c/(gA) et R = Lambda.dx/(2.g.D.A^2) :

    C+ :  H_P = CP - B.Q_P     CP = H_A + B.Q_A - R.Q_A.|Q_A|
    C- :  H_P = CM + B.Q_P     CM = H_B - B.Q_B + R.Q_B.|Q_B|

Le pas dt est commun ; N_i = round(L_i / (c_i.dt)) et la celerite est
AJUSTEE a L_i/(N_i.dt). L'ajustement est rapporte (`wave_speed_adjustment`),
jamais tu : c'est l'approximation propre au maillage fixe.

Noeuds : charge imposee (reservoir), ou bilan de debit sur les conduites et
les vannes qui s'y raccordent (charge commune). Vannes : liens sans longueur,
H_amont - H_aval = K(t).Q|Q| ; K infini = vanne fermee. Le regime initial est
le regime PERMANENT du meme modele (memes pertes), resolu ici.
"""

import math
import warnings

import numpy as np
from scipy.optimize import root

G = 9.80665


# ---------------------------------------------------------------------------
# Formules de la source
# ---------------------------------------------------------------------------

def liquid_bulk_modulus(fluid, T_K, P_Pa=101325.0):
    """Module d'elasticite volumique du liquide, epsilon = rho . a^2 (Pa),
    Frelin eq. (13) p.5. La celerite du son `a` et `rho` viennent de CoolProp
    (invariant n.6) ; pour l'eau a 20 degC : ~2,2 GPa."""
    from CoolProp.CoolProp import PropsSI
    rho = PropsSI('D', 'T', T_K, 'P', P_Pa, fluid)
    a = PropsSI('A', 'T', T_K, 'P', P_Pa, fluid)
    return rho * a * a


def wave_speed(rho, bulk_modulus, D_inner, wall_thickness, young_modulus):
    """Celerite des ondes de pression dans une conduite MINCE deformable,
    c = 1 / sqrt(rho . (Di/(e.E) + 1/epsilon)) -- Frelin eq. (40) p.9.
    Hypothese de la source : tube mince (e << Di) ; pour un tube epais, la
    source donne la constante K du tableau 1 (non implementee ici).

    L'eq. (39) p.9 pose Re^2 = Ri^2 + 2.e.Ri : elle neglige e^2, soit la fraction
    e/Di du terme garde. Avertissement au-dela de 10 % (seuil numerique choisi
    ici, la source n'en donne pas)."""
    for name, v in (('rho', rho), ('bulk_modulus', bulk_modulus), ('D_inner', D_inner),
                    ('wall_thickness', wall_thickness), ('young_modulus', young_modulus)):
        if not v > 0:
            raise ValueError("wave_speed : %s doit etre > 0, recu %r" % (name, v))
    if wall_thickness > 0.1 * D_inner:           # VB49
        warnings.warn("wave_speed : epaisseur / diametre = %.2g, tube epais ; la formule de tube "
                      "mince (Frelin eq. 40) neglige cette fraction de la section"
                      % (wall_thickness / D_inner), stacklevel=2)
    return 1.0 / math.sqrt(rho * (D_inner / (wall_thickness * young_modulus)
                                  + 1.0 / bulk_modulus))


def joukowsky_head(c, delta_V, g=G):
    """Surpression (m de colonne) d'un arret brusque de vitesse delta_V :
    dp = rho.c.dV -> dh = c.dV/g -- Frelin eq. (9) p.5 (celerite c de la
    conduite, eq. 40)."""
    return c * delta_V / g


def K_from_kv(kv, rho):
    """Coefficient K (m/(m3/s)^2) d'une vanne de Kv donne (m3/h sous 1 bar) :
    dp = (Q_m3h/Kv)^2 . 1e5 Pa (definition du Kv, eau) -> h = K.Q^2 avec
    K = 1e5 . 3600^2 / (rho.g.Kv^2). Meme convention que `network.KvElement`
    (densite relative non appliquee : eau)."""
    if not kv > 0:
        raise ValueError("Kv doit etre > 0, recu %r" % (kv,))
    return 1.0e5 * 3600.0 ** 2 / (rho * G * kv * kv)


def linear_closure(K0, T, t_start=0.0):
    """Loi de fermeture de l'exemple de Frelin (§4.5, p.12) :
    xi_vanne = K0.q^2 / (1 - t/T)^2, soit une SECTION de passage qui decroit
    lineairement de 100 % a 0 en T secondes (a partir de t_start). Rend la
    fonction K(t) a passer a `add_valve` ; K infini une fois la vanne fermee."""
    if not T > 0:
        raise ValueError("T doit etre > 0, recu %r" % (T,))

    def K(t):
        u = (t - t_start) / T
        if u <= 0.0:
            return K0
        if u >= 1.0:
            return math.inf
        return K0 / (1.0 - u) ** 2
    return K


# ---------------------------------------------------------------------------
# Reseau transitoire
# ---------------------------------------------------------------------------

class TransientNode:
    def __init__(self, name, head=None, demand=0.0, elevation=0.0):
        self.name = name
        self.fixed_head = None if head is None else float(head)   # m
        self.demand = float(demand)                                # m3/s sortant
        self.elevation = float(elevation)                          # m
        self.H = self.fixed_head


class TransientPipe:
    def __init__(self, name, a, b, L, D, c, friction_factor=0.0):
        if L <= 0 or D <= 0 or c <= 0 or friction_factor < 0:
            raise ValueError("conduite %r : L, D, c > 0 et Lambda >= 0 requis" % name)
        self.name, self.a, self.b = name, a, b
        self.L, self.D, self.c_input = float(L), float(D), float(c)
        self.f = float(friction_factor)
        self.A = math.pi * self.D ** 2 / 4.0
        self.N = None
        self.c = None
        self.H = None
        self.Q = None

    def steady_resistance(self):
        """R_L tel que H_a - H_b = R_L.Q|Q| (Darcy sur toute la longueur)."""
        return self.f * self.L / (2.0 * G * self.D * self.A ** 2)


class TransientValve:
    """Lien sans longueur : H_amont - H_aval = K(t).Q|Q| + dz - H_pompe(Q)
    (K en m/(m3/s)^2).

    `K` : constante, ou fonction du temps (s) ; math.inf = lien ferme.
    `dz` : denivele porte par le lien (m, montee de a vers b).
    `pump_head` : fonction H(Q_m3s) (m) d'une pompe EN MARCHE portee par le
    lien -- sa courbe permanente, supposee valable a chaque instant (vitesse
    constante ; l'ARRET d'une pompe et son inertie ne sont pas modelises).

    VALIDATION (09/12/2026, VA102) : Frelin, « Coups de bélier », Techniques
    de l'Ingénieur BM 4 176 (2002), §4.5 p. 12 (vanne fermée en T = 2,1 s,
    xi = 635 q^2 / (1 - t/T)^2) et tableaux 7-8 p. 25 (solution exacte par
    les caractéristiques) : débit de la vanne à 1,5e-3 m3/s et charge amont
    à 0,1 m à chaque date du tableau ; régime permanent q = sqrt(153/635) à
    1e-9. Test : test/Hydraulic/test_coup_de_belier.py.
    """

    def __init__(self, name, a, b, K, dz=0.0, pump_head=None):
        self.name, self.a, self.b = name, a, b
        self._K = K
        self.dz = float(dz)
        self.pump_head = pump_head
        self.Q = 0.0

    def K(self, t):
        k = self._K(t) if callable(self._K) else self._K
        k = float(k)
        if k < 0:
            raise ValueError("vanne %r : K(t) < 0 a t = %g" % (self.name, t))
        return k

    def head_drop(self, t, Q):
        """H_amont - H_aval necessaire pour faire passer Q (croissant en Q)."""
        h = self.K(t) * Q * abs(Q) + self.dz
        if self.pump_head is not None:
            h -= self.pump_head(Q)
        return h

    def head_drop_derivative(self, t, Q):
        """d(head_drop)/dQ, analytique pour K.Q|Q|, centree pour la pompe."""
        d = 2.0 * self.K(t) * abs(Q)
        if self.pump_head is not None:
            h = 1e-7 * max(1.0, abs(Q))
            d -= (self.pump_head(Q + h) - self.pump_head(Q - h)) / (2.0 * h)
        return d

    def flow(self, t, Ha, Hb):
        k = self.K(t)
        if math.isinf(k):
            return 0.0
        dh = Ha - Hb
        if self.pump_head is None:
            if k == 0.0:
                raise ValueError("vanne %r : K = 0 (perte nulle) -- utiliser une conduite "
                                 "ou fusionner les noeuds" % self.name)
            dh -= self.dz
            return math.copysign(math.sqrt(abs(dh) / k), dh)
        # pompe : inverser head_drop(Q) = dh (fonction monotone tant que la
        # courbe de pompe est decroissante) -- encadrement puis brentq
        from scipy.optimize import brentq
        lo, hi = -1.0, 1.0
        while self.head_drop(t, lo) > dh:
            lo *= 2.0
            if lo < -1e6:
                raise ValueError("lien %r : debit introuvable (courbe de pompe ?)" % self.name)
        while self.head_drop(t, hi) < dh:
            hi *= 2.0
            if hi > 1e6:
                raise ValueError("lien %r : debit introuvable (courbe de pompe ?)" % self.name)
        return brentq(lambda q: self.head_drop(t, q) - dh, lo, hi, xtol=1e-12, rtol=1e-12)


class TransientResult:
    def __init__(self):
        self.times = []
        self.node_heads = {}          # {noeud: [m]}
        self.pipe_flows = {}          # {conduite: {'start': [m3/s], 'end': [m3/s]}}
        self.valve_flows = {}         # {vanne: [m3/s]}
        self.head_max = {}            # {conduite: np.array par section}
        self.head_min = {}
        self.events = []              # [(t, texte)]
        self.completed = False
        self.dt = None
        self.wave_speed_adjustment = {}   # {conduite: (c saisie, c retenue, ecart relatif)}
        self.steady = None            # regime initial {'heads', 'pipe_flows', 'valve_flows'}
        self.profiles = {}            # {t: {conduite: (s [m], H [m], Q [m3/s])}}

    def max_head(self, node):
        return max(self.node_heads[node])

    def min_head(self, node):
        return min(self.node_heads[node])


class TransientNetwork:
    """Reseau de conduites en regime transitoire (coups de belier).

    net = TransientNetwork(fluid='water', T_K=293.15)
    net.add_node('R', head=153.0)                   # reservoir
    net.add_node('V')                               # noeud libre
    net.add_node('ATM', head=0.0)
    net.add_pipe('conduite', 'R', 'V', L=600, D=0.5, c=1200, friction_factor=0.0)
    net.add_valve('vanne', 'V', 'ATM', K=lambda t: 635/(1 - t/2.1)**2 if t < 2.1 else math.inf)
    res = net.run(t_end=5.0, dt=0.025)

    `P_atm` et les altitudes des noeuds servent a la pression ABSOLUE
    p = P_atm + rho.g.(H - z), confrontee a la pression de vapeur (cavitation).
    """

    def __init__(self, fluid='water', T_K=293.15, P_atm=101325.0, rho=None,
                 vapour_pressure=None):
        self.fluid, self.T_K, self.P_atm = fluid, float(T_K), float(P_atm)
        from CoolProp.CoolProp import PropsSI
        self.rho = float(rho) if rho is not None else PropsSI('D', 'T', self.T_K, 'P',
                                                              self.P_atm, fluid)
        if vapour_pressure is not None:
            self.p_vap = float(vapour_pressure)
        else:
            try:
                self.p_vap = PropsSI('P', 'T', self.T_K, 'Q', 0, fluid)
            except Exception:
                self.p_vap = None            # liquides INCOMP : cavitation non verifiee
        self.nodes, self.pipes, self.valves = {}, {}, {}

    # -- construction -------------------------------------------------------
    def add_node(self, name, head=None, demand=0.0, elevation=0.0):
        if name in self.nodes:
            raise ValueError("noeud %r deja defini" % name)
        self.nodes[name] = TransientNode(name, head, demand, elevation)
        return self.nodes[name]

    def _check_ends(self, name, a, b):
        if name in self.pipes or name in self.valves:
            raise ValueError("lien %r deja defini" % name)
        for n in (a, b):
            if n not in self.nodes:
                raise ValueError("noeud %r inconnu (lien %r)" % (n, name))
        if a == b:
            raise ValueError("lien %r : extremites confondues" % name)

    def add_pipe(self, name, a, b, L, D, c, friction_factor=0.0):
        self._check_ends(name, a, b)
        self.pipes[name] = TransientPipe(name, a, b, L, D, c, friction_factor)
        return self.pipes[name]

    def add_valve(self, name, a, b, K, dz=0.0, pump_head=None):
        self._check_ends(name, a, b)
        self.valves[name] = TransientValve(name, a, b, K, dz, pump_head)
        return self.valves[name]

    # -- regime permanent initial ------------------------------------------
    def steady_state(self, t=0.0):
        """Regime permanent du MEME modele (Darcy dans les conduites, K(t)
        dans les vannes) : c'est le regime initial du transitoire."""
        free = [n for n, nd in self.nodes.items() if nd.fixed_head is None]
        pipes, valves = list(self.pipes.values()), list(self.valves.values())
        closed = {v.name for v in valves if math.isinf(v.K(t))}
        np_, nv = len(pipes), len(valves)
        fixed_h = [nd.fixed_head for nd in self.nodes.values() if nd.fixed_head is not None]
        if not fixed_h:
            raise ValueError("aucun noeud a charge imposee : niveau de charge indetermine")

        def heads(x):
            h = {n: nd.fixed_head for n, nd in self.nodes.items() if nd.fixed_head is not None}
            for j, n in enumerate(free):
                h[n] = x[np_ + nv + j]
            return h

        def residuals(x):
            h = heads(x)
            r = []
            for i, p in enumerate(pipes):
                q = x[i]
                r.append(h[p.a] - h[p.b] - p.steady_resistance() * q * abs(q))
            for k, v in enumerate(valves):
                q = x[np_ + k]
                if v.name in closed:
                    r.append(q)
                else:
                    r.append(h[v.a] - h[v.b] - v.head_drop(t, q))
            for n in free:
                s = -self.nodes[n].demand
                for i, p in enumerate(pipes):
                    s += x[i] if p.b == n else 0.0
                    s -= x[i] if p.a == n else 0.0
                for k, v in enumerate(valves):
                    s += x[np_ + k] if v.b == n else 0.0
                    s -= x[np_ + k] if v.a == n else 0.0
                r.append(s)
            return np.asarray(r)

        x0 = np.concatenate([np.full(np_ + nv, 0.05), np.full(len(free), float(np.mean(fixed_h)))])
        sol = root(residuals, x0, method='hybr', options={'xtol': 1e-13})
        res = residuals(sol.x)
        if not np.max(np.abs(res)) < 1e-9:
            sol = root(residuals, sol.x, method='lm', options={'xtol': 1e-15, 'ftol': 1e-15})
            res = residuals(sol.x)
        if not np.max(np.abs(res)) < 1e-9:
            raise ValueError("regime permanent initial non converge (residu %.3g)"
                             % np.max(np.abs(res)))
        h = heads(sol.x)
        return {'heads': h,
                'pipe_flows': {p.name: float(sol.x[i]) for i, p in enumerate(pipes)},
                'valve_flows': {v.name: float(sol.x[np_ + k]) for k, v in enumerate(valves)}}

    # -- transitoire ---------------------------------------------------------
    def _discretize(self, dt, result):
        for p in self.pipes.values():
            N = max(1, int(round(p.L / (p.c_input * dt))))
            p.N = N
            p.c = p.L / (N * dt)
            result.wave_speed_adjustment[p.name] = (p.c_input, p.c, p.c / p.c_input - 1.0)
            p.dx = p.L / N
            p.B = p.c / (G * p.A)
            p.R = p.f * p.dx / (2.0 * G * p.D * p.A ** 2)

    def _node_links(self):
        ends, starts, vin, vout = ({n: [] for n in self.nodes} for _ in range(4))
        for p in self.pipes.values():
            ends[p.b].append(p)
            starts[p.a].append(p)
        for v in self.valves.values():
            vout[v.a].append(v)
            vin[v.b].append(v)
        return ends, starts, vin, vout

    def _solve_linked_newton(self, t, linked, heads, CP, CM, ends, starts, vin, vout,
                             tol=1e-10, max_iter=60):
        """Noeuds relies par des vannes / pompes : inconnues = leurs charges ET
        les debits des liens. Les equations de lien sont EXPLICITES
        (H_a - H_b - perte(Q) = 0) : ni racine carree ni inversion de courbe de
        pompe, jacobienne analytique. Amorce : etat du pas precedent. Rend False
        si Newton echoue (repli sur scipy.optimize.root, plus lent)."""
        links = sorted({v.name: v for n in linked for v in vin[n] + vout[n]}.values(),
                       key=lambda v: v.name)
        ni, nl = len(linked), len(links)
        idx = {n: i for i, n in enumerate(linked)}
        x = np.array([self.nodes[n].H for n in linked] + [v.Q for v in links], dtype=float)
        closed = [math.isinf(v.K(t)) for v in links]
        for _ in range(max_iter):
            h = dict(heads)
            h.update(zip(linked, x[:ni]))
            F = np.zeros(ni + nl)
            J = np.zeros((ni + nl, ni + nl))
            for n in linked:
                i = idx[n]
                F[i] = -self.nodes[n].demand
                for p in ends[n]:
                    F[i] += (CP[p.name] - h[n]) / p.B
                    J[i, i] -= 1.0 / p.B
                for p in starts[n]:
                    F[i] -= (h[n] - CM[p.name]) / p.B
                    J[i, i] -= 1.0 / p.B
            for j, v in enumerate(links):
                q = x[ni + j]
                row = ni + j
                if v.b in idx:
                    F[idx[v.b]] += q
                    J[idx[v.b], row] += 1.0
                if v.a in idx:
                    F[idx[v.a]] -= q
                    J[idx[v.a], row] -= 1.0
                if closed[j]:
                    F[row] = q
                    J[row, row] = 1.0
                    continue
                F[row] = h[v.a] - h[v.b] - v.head_drop(t, q)
                if v.a in idx:
                    J[row, idx[v.a]] = 1.0
                if v.b in idx:
                    J[row, idx[v.b]] = -1.0
                J[row, row] = -v.head_drop_derivative(t, q)
            if np.max(np.abs(F)) < tol:
                break
            try:
                step = np.linalg.solve(J, -F)
            except np.linalg.LinAlgError:
                return False
            x = x + step
        else:
            return False
        for n, hv in zip(linked, x[:ni]):
            heads[n] = float(hv)
        return True

    def run(self, t_end, dt=None, reaches_min=10, max_speed_adjustment=0.05,
            snapshots=()):
        """Integre le transitoire de 0 a t_end.

        `dt` : pas de temps (s). Par defaut, la plus courte conduite recoit
        `reaches_min` troncons. La celerite de chaque conduite est ajustee a
        L/(N.dt) ; au-dela de `max_speed_adjustment` (5 %) le calcul est
        REFUSE plutot que de propager des ondes sensiblement trop lentes ou
        trop rapides -- diminuer dt.
        `snapshots` : dates (s) ou relever le PROFIL h(s), q(s) de chaque
        conduite (arrondies au pas de temps).
        Arret explicite (evenement, completed=False) si la pression ABSOLUE
        passe sous la pression de vapeur : rupture de colonne (Frelin §5.6),
        hors du domaine de la methode.
        """
        if not self.pipes:
            raise ValueError("aucune conduite : pas de propagation d'ondes")
        out = TransientResult()
        if dt is None:
            dt = min(p.L / p.c_input for p in self.pipes.values()) / reaches_min
        out.dt = float(dt)
        self._discretize(dt, out)
        worst = max(abs(v[2]) for v in out.wave_speed_adjustment.values())
        if worst > max_speed_adjustment:
            raise ValueError("ajustement de celerite de %.1f %% > %.1f %% : diminuer dt "
                             "(maillage fixe, une conduite trop courte pour ce pas)"
                             % (100 * worst, 100 * max_speed_adjustment))

        steady = self.steady_state(0.0)
        out.steady = steady
        for n, nd in self.nodes.items():
            nd.H = steady['heads'][n]
        for p in self.pipes.values():
            q = steady['pipe_flows'][p.name]
            Ha, Hb = steady['heads'][p.a], steady['heads'][p.b]
            p.Q = np.full(p.N + 1, q)
            p.H = Ha + (Hb - Ha) * np.linspace(0.0, 1.0, p.N + 1)
            out.head_max[p.name] = p.H.copy()
            out.head_min[p.name] = p.H.copy()
        for v in self.valves.values():
            v.Q = steady['valve_flows'][v.name]
        ends, starts, vin, vout = self._node_links()
        free = [n for n, nd in self.nodes.items() if nd.fixed_head is None]
        linked = [n for n in free if vin[n] or vout[n]]
        plain = [n for n in free if not (vin[n] or vout[n])]

        def record(t):
            out.times.append(t)
            for n, nd in self.nodes.items():
                out.node_heads.setdefault(n, []).append(nd.H)
            for p in self.pipes.values():
                d = out.pipe_flows.setdefault(p.name, {'start': [], 'end': []})
                d['start'].append(float(p.Q[0]))
                d['end'].append(float(p.Q[-1]))
                np.maximum(out.head_max[p.name], p.H, out=out.head_max[p.name])
                np.minimum(out.head_min[p.name], p.H, out=out.head_min[p.name])
            for v in self.valves.values():
                out.valve_flows.setdefault(v.name, []).append(v.Q)

        def cavitation(t):
            if self.p_vap is None:
                return False
            for p in self.pipes.values():
                za, zb = self.nodes[p.a].elevation, self.nodes[p.b].elevation
                z = za + (zb - za) * np.linspace(0.0, 1.0, p.N + 1)
                pabs = self.P_atm + self.rho * G * (p.H - z)
                j = int(np.argmin(pabs))
                if pabs[j] < self.p_vap:
                    out.events.append((t, "CAVITATION : conduite %s a s = %.1f m, pression "
                                          "absolue %.3f bar < p_vap %.4f bar -- rupture de "
                                          "colonne, hors du domaine de la methode "
                                          "(Frelin §5.6) : calcul arrete"
                                       % (p.name, j * p.dx, pabs[j] / 1e5, self.p_vap / 1e5)))
                    return True
            return False

        snap_steps = {int(round(ts / dt)): ts for ts in snapshots}

        def snapshot(k):
            if k in snap_steps:
                out.profiles[snap_steps[k]] = {
                    p.name: (np.linspace(0.0, p.L, p.N + 1), p.H.copy(), p.Q.copy())
                    for p in self.pipes.values()}

        record(0.0)
        snapshot(0)
        nsteps = int(round(t_end / dt))
        for k in range(1, nsteps + 1):
            t = k * dt
            new = {}
            CP, CM = {}, {}
            for p in self.pipes.values():
                H, Q, B, R = p.H, p.Q, p.B, p.R
                Hn, Qn = H.copy(), Q.copy()
                if p.N > 1:
                    cp = H[:-2] + B * Q[:-2] - R * Q[:-2] * np.abs(Q[:-2])
                    cm = H[2:] - B * Q[2:] + R * Q[2:] * np.abs(Q[2:])
                    Hn[1:-1] = 0.5 * (cp + cm)
                    Qn[1:-1] = (cp - cm) / (2.0 * B)
                CP[p.name] = H[-2] + B * Q[-2] - R * Q[-2] * abs(Q[-2])
                CM[p.name] = H[1] - B * Q[1] + R * Q[1] * abs(Q[1])
                new[p.name] = (Hn, Qn)

            # charges nodales : bilan sur conduites (C+/C-) et vannes
            heads = {n: nd.fixed_head for n, nd in self.nodes.items() if nd.fixed_head is not None}

            # noeuds SANS lien : forme fermee (ils ne dependent que de CP/CM) ;
            # noeuds relies par des vannes / pompes : resolus ensemble.
            for n in plain:
                num = -self.nodes[n].demand
                den = 0.0
                for p in ends[n]:
                    num += CP[p.name] / p.B
                    den += 1.0 / p.B
                for p in starts[n]:
                    num += CM[p.name] / p.B
                    den += 1.0 / p.B
                if den == 0.0:
                    raise ValueError("noeud %r sans conduite ni vanne" % n)
                heads[n] = num / den
            if linked and not self._solve_linked_newton(t, linked, heads, CP, CM, ends,
                                                          starts, vin, vout):
                def balance_linked(h_link):
                    h = dict(heads)
                    h.update(zip(linked, h_link))
                    r = []
                    for n in linked:
                        s_ = -self.nodes[n].demand
                        for p in ends[n]:
                            s_ += (CP[p.name] - h[n]) / p.B
                        for p in starts[n]:
                            s_ -= (h[n] - CM[p.name]) / p.B
                        for v in vin[n]:
                            s_ += v.flow(t, h[v.a], h[v.b])
                        for v in vout[n]:
                            s_ -= v.flow(t, h[v.a], h[v.b])
                        r.append(s_)
                    return np.asarray(r)
                guess = np.array([self.nodes[n].H for n in linked])
                sol = root(balance_linked, guess, method='hybr', options={'xtol': 1e-12})
                resid = np.max(np.abs(balance_linked(sol.x)))
                if not resid < 1e-9:
                    out.events.append((t, "bilan nodal non resolu (residu %.3g m3/s) : "
                                          "calcul arrete" % resid))
                    return out
                for n, hv in zip(linked, sol.x):
                    heads[n] = float(hv)
            for n, hv in heads.items():
                self.nodes[n].H = hv
            for p in self.pipes.values():
                Hn, Qn = new[p.name]
                Hn[-1] = heads[p.b]
                Qn[-1] = (CP[p.name] - heads[p.b]) / p.B
                Hn[0] = heads[p.a]
                Qn[0] = (heads[p.a] - CM[p.name]) / p.B
                p.H, p.Q = Hn, Qn
            for v in self.valves.values():
                v.Q = v.flow(t, heads[v.a], heads[v.b])
            record(t)
            snapshot(k)
            if cavitation(t):
                return out
        out.completed = True
        return out


# ---------------------------------------------------------------------------
# Depuis un reseau PERMANENT resolu (HydraulicNetwork), 2026-09-24
# ---------------------------------------------------------------------------

class ConversionReport:
    """Ce que la conversion permanent -> transitoire a fait, et approche."""

    def __init__(self):
        self.pipes_of_branch = {}      # {branche: [conduites transitoires]}
        self.closing_link = None       # nom du lien qui porte la vanne qui se ferme
        self.approximations = []       # textes
        self.check_valve_branches = []
        self.lumped_pipes = []         # [(branche, longueur)] traites sans onde


def from_hydraulic_network(net, result, wave_speed, closing=None, T_close=None,
                           t_start=0.0, lump_shorter_than=0.0):
    """Construit le TransientNetwork d'un reseau permanent resolu.

    `net`, `result` : HydraulicNetwork et son resultat (regime initial).
    `wave_speed` : celerite (m/s), une valeur ou {branche: valeur} -- donnee
      de l'utilisateur (eq. 40 : `wave_speed()` pour la calculer).
    `closing` : element du reseau (vanne) qui se ferme, selon la loi de
      Frelin §4.5 (`linear_closure`) en `T_close` secondes a partir de
      `t_start` ; None = aucun organe manoeuvre.

    Conversion :
      * charges PIEZOMETRIQUES H = p/(rho.g) + z ; les altitudes des noeuds
        sont reconstituees a partir des deniveles (`PipeElement.dz`) ; une
        maille de denivele non nul est refusee ;
      * PipeElement -> conduite, Lambda tire du frottement PERMANENT ;
      * pertes singulieres (coudes, tes, Kv, vannes TA, regulateurs, clapets)
        -> REPARTIES sur les conduites de leur branche (longueur equivalente)
        ou, sans conduite, lien a K constant ;
      * PumpElement en marche et vanne qui se ferme -> liens, a leur place ;
      * tuyau plus court que `lump_shorter_than` (m) -> perte CONCENTREE (pas
        de propagation : son temps de parcours est negligeable) ; sans cela, le
        maillage fixe imposerait un pas minuscule. Liste dans le rapport.
    Approximations ECRITES dans le rapport : coefficients des tes et
    regulateurs de dp FIGES au regime permanent ; clapets = pertes (un
    reflux au travers est SIGNALE apres calcul, `check_valve_reversals`).
    Rend (TransientNetwork, ConversionReport).
    """
    from ThermodynamicCycles.Hydraulic.network import (
        CheckValveElement, DpRegulatorElement, PipeElement, PumpElement, TeeElement,
    )
    if closing is not None and not (T_close and T_close > 0):
        raise ValueError("vanne manoeuvree sans duree de fermeture T_close > 0")
    rho = result.rho
    report = ConversionReport()
    # P_atm = 0 : les charges sont des charges de pression ABSOLUE (+ z), la
    # pression absolue est donc rho.g.(H - z) -- controle de cavitation direct.
    tn = TransientNetwork(fluid=net.fluid, T_K=net.T_K, P_atm=0.0, rho=rho,
                          vapour_pressure=net.saturation_pressure())

    # -- altitudes : propagation des deniveles branche par branche ----------
    z = {}
    adj = {n: [] for n in net.nodes}
    for b, br in net.branches.items():
        dz = sum(e.dz for e in br.elements if isinstance(e, PipeElement))
        adj[br.from_node].append((br.to_node, dz, b))
        adj[br.to_node].append((br.from_node, -dz, b))
    for start in net.nodes:
        if start in z:
            continue
        z[start] = 0.0
        stack = [start]
        while stack:
            n = stack.pop()
            for other, dz, b in adj[n]:
                if other not in z:
                    z[other] = z[n] + dz
                    stack.append(other)
                elif abs(z[other] - (z[n] + dz)) > 1e-6:
                    raise ValueError("deniveles incoherents dans une maille (branche %r) : "
                                     "altitude de %r ambigue" % (b, other))

    for name, node in net.nodes.items():
        head = None
        if node.fixed_pressure is not None:
            head = node.fixed_pressure / (rho * G) + z[name]
        tn.add_node(name, head=head, demand=node.demand / rho, elevation=z[name])

    speeds = wave_speed if isinstance(wave_speed, dict) else None
    heads = {b: result.pressures[net.branches[b].from_node]
             - result.pressures[net.branches[b].to_node] for b in net._order}
    ctx = net._context(result.flows, heads, result.pressures)
    frozen = set()

    for b in net._order:
        br = net.branches[b]
        m = result.flows[b]
        Q = m / rho
        c = speeds.get(b) if speeds else wave_speed
        all_pipes = [e for e in br.elements if isinstance(e, PipeElement)]
        pipes = [e for e in all_pipes if e.L >= lump_shorter_than]
        lumped = [e for e in all_pipes if e.L < lump_shorter_than]
        for e in lumped:
            report.lumped_pipes.append((b, e.L))
        if any(isinstance(e, CheckValveElement) for e in br.elements):
            report.check_valve_branches.append(b)
        for e in br.elements:
            if isinstance(e, (TeeElement, DpRegulatorElement)):
                frozen.add(type(e).__name__)
        # pertes singulieres (hors conduites, pompes, vanne manoeuvree)
        local = 0.0
        for e in lumped:                      # frottement des tuyaux concentres
            # friction_dp est une valeur ABSOLUE : signe du debit
            local += math.copysign(e.friction_dp(m, ctx), m) if m != 0.0 else 0.0
        for e in br.elements:
            if isinstance(e, (PipeElement, PumpElement)) or e is closing:
                continue
            if isinstance(e, DpRegulatorElement):
                local += e.last_dp if e.last_dp is not None else e.dp(m, ctx)
            else:
                local += e.dp(m, ctx)
        K_local = local / (rho * G * Q * abs(Q)) if Q != 0.0 else 0.0
        if Q == 0.0 and local != 0.0:
            report.approximations.append("branche %s a debit nul : pertes singulieres "
                                         "non etalonnables, ignorees" % b)

        # segments dans l'ordre de la branche
        segments = []
        dz_pending = 0.0                      # denivele des tuyaux concentres
        for e in br.elements:
            if isinstance(e, PipeElement) and e in lumped:
                dz_pending += e.dz
                continue
            if isinstance(e, PipeElement):
                segments.append(('pipe', e))
            elif (isinstance(e, PumpElement) and e.running) or e is closing:
                if segments and segments[-1][0] == 'link':
                    segments[-1][1].append(e)
                else:
                    segments.append(('link', [e]))
        if not pipes and not any(s[0] == 'link' for s in segments):
            segments.append(('link', []))          # branche de pertes pures
        total_L = sum(p.L for p in pipes)

        names = []
        prev = br.from_node
        for i, (kind, obj) in enumerate(segments):
            last = i == len(segments) - 1
            nxt = br.to_node if last else "%s#%d" % (b, i + 1)
            if not last:
                z_mid = tn.nodes[prev].elevation + (obj.dz if kind == 'pipe' else 0.0)
                if i == 0:
                    z_mid += dz_pending       # altitude : deniveles concentres en tete
                tn.add_node(nxt, elevation=z_mid)
            if kind == 'pipe':
                p = obj
                A = math.pi * p.d ** 2 / 4.0
                V = Q / A
                f = 0.0
                if V != 0.0:
                    f = abs(p.friction_dp(m, ctx)) * 2.0 * p.d / (p.L * rho * V * V)
                # longueur equivalente des pertes singulieres, au prorata
                R_add = K_local * p.L / total_L
                f_eff = f + R_add * 2.0 * G * p.d * A ** 2 / p.L
                if f_eff < 0:
                    raise ValueError("branche %s : recuperation de pression singuliere "
                                     "superieure au frottement -- non representable" % b)
                cname = "%s/p%d" % (b, i)
                tn.add_pipe(cname, prev, nxt, L=p.L, D=p.d, c=c, friction_factor=f_eff)
                names.append(cname)
            else:
                elems = obj
                pump = next((e for e in elems if isinstance(e, PumpElement)), None)
                valve = closing if closing in elems else None
                K0 = K_local if not pipes else 0.0
                lname = "%s/v%d" % (b, i)
                if valve is not None:
                    dpv = valve.dp(m, ctx)
                    Kv = dpv / (rho * G * Q * abs(Q)) if Q != 0.0 else math.inf
                    law = linear_closure(Kv, T_close, t_start)
                    Kfun = (lambda t, law=law, K0=K0: K0 + law(t))
                    report.closing_link = lname
                else:
                    Kfun = K0
                pump_head = None
                if pump is not None:
                    pump_head = (lambda q, pump=pump: pump.head(q * 3600.0))
                if pump is None and valve is None and K0 <= 0.0:
                    raise ValueError("branche %s sans conduite ni perte : a fusionner" % b)
                tn.add_valve(lname, prev, nxt, Kfun, pump_head=pump_head)
            prev = nxt
        report.pipes_of_branch[b] = names

    if closing is not None and report.closing_link is None:
        raise ValueError("la vanne a manoeuvrer n'appartient a aucune branche du reseau")
    for kind in sorted(frozen):
        report.approximations.append("%s : coefficient FIGE au regime permanent "
                                     "pendant le transitoire" % kind)
    if report.check_valve_branches:
        report.approximations.append("clapets traites comme des pertes : un reflux "
                                     "transitoire au travers n'est pas bloque (signale)")
    return tn, report


def check_valve_reversals(result, report):
    """Branches a clapet ou le transitoire fait REFLUER le debit : le modele
    ne bloque pas ce reflux (clapet = perte) -- la fermeture du clapet et son
    coup de belier propre ne sont PAS calcules. Rend [(t, texte)]."""
    out = []
    for b in report.check_valve_branches:
        for cname in report.pipes_of_branch.get(b, []):
            flows = result.pipe_flows[cname]['start']
            if min(flows) < 0:
                k = int(np.argmin(flows))
                out.append((result.times[k], "branche %s : reflux transitoire au travers "
                                             "d'un clapet (%.4f m3/s) -- non modelise"
                            % (b, flows[k])))
                break
    return out
