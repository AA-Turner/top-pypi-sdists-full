# -*- coding: utf-8 -*-
"""Manifold -- distributeur et collecteur a N piquages (10/11/2026).

Un distributeur (ou << nourrice >>) repartit un debit entre plusieurs departs ;
un collecteur rassemble plusieurs retours. Aucun des deux n'existait comme
objet : il fallait enchainer des tes a la main.

CE QUE FAIT CE MODULE -- ET CE QU'IL DELEGUE
--------------------------------------------
Il n'apporte AUCUNE correlation. Il ASSEMBLE, dans un
`HydraulicNetwork` (solveur nodal), des briques deja presentes et deja
confrontees a leurs sources :

    troncon de collecteur   PipeElement   Darcy-Weisbach de StraightPipe
    piquage (distribution)  TeeElement    Idel'chik, Diag. 7.18 (branche) et
                                          7.20 (passage droit)
    piquage (collecte)      TeeElement    Idel'chik, Diag. 7.4

La repartition des debits entre les piquages n'est donc PAS une donnee : c'est
un RESULTAT du solveur, qui depend de ce qui est branche sur chaque piquage.

DEUX MODELES
------------
`model='detailed'` (defaut)
    Une jonction par piquage, reliees par les troncons du collecteur. Rend le
    frottement entre piquages, la variation de pression le long du collecteur
    quand la vitesse change, et la perte de chaque te selon son rapport de
    debit. C'est le modele a prendre quand le collecteur n'est pas tres gros
    devant ses departs.

`model='pressure_node'`
    Tous les piquages voient la MEME pression (un seul noeud), plus une perte
    d'entree `tap_zeta` par piquage, rapportee a la vitesse dans le piquage.
    `tap_zeta` n'a PAS de valeur par defaut physique : 0 (defaut) est le noeud
    de pression pur, et le dit. C'est le modele d'un collecteur largement
    dimensionne.

L'ecart entre les deux est justement ce qui dit si le collecteur compte :
`Object.calculate()` publie `maldistribution`, l'ecart relatif maximal des
debits de piquage a leur moyenne.

LIMITES DECLAREES
-----------------
- ALIMENTATION EN MILIEU DE COLLECTEUR : le debit se partage en deux sens a
  partir du piquage d'alimentation. La perte de ce partage N'EST PAS
  CALCULEE (aucune correlation retenue pour un te alimente par sa branche et
  debitant des deux cotes) : `feed_split_unmodelled` passe a True et le
  resultat le rappelle. Alimente par une EXTREMITE, le collecteur n'a pas
  cette lacune.
- Le te divergent herite de l'ecart documente de `DivergingTee` (+23 % avec
  la table Idel'chik, DOCUMENTE, NON CORRIGE).
- ECART AU DIAGRAMME 7.40 (Idel'chik 2008 p. 567), mesure contre la TABLE
  imprimee (K1 = 0, L/Dh 5-10, `idelchik_supply_header_zeta_table`) depuis le
  09/12/2026 (demande de la loop doc -fr) : distributeur debouchant
  librement, six cas de L/Dh 8 a 10 : +1, -3, -11, -18, -20, -26 % pour
  A1' = 0,93 ; 1,01 ; 1,19 ; 1,27 ; 2,07 ; 1,58. VALIDE a 3 % pres pour
  A1' <= 1 ; au-dela le modele assemble SOUS-ESTIME, DOCUMENTE, NON CORRIGE.
  La formule 2,63 - 0,54.A1' (anciennement seule comparee, -11 a -37 %)
  s'ecarte elle-meme de sa table : 2,128 contre 1,87 a A1' = 0,93.
- Section CONSTANTE : pas de collecteur retreint (Idel'chik, ch.7 par.49,
  le recommande pour egaliser les debits ; non modelise).
- Regime permanent, un seul fluide, pas de bilan thermique : ce sont les
  limites du solveur nodal.
"""

import math

import pandas as pd

from ThermodynamicCycles.References import cite


KINDS = ('distributor', 'collector')
MODELS = ('detailed', 'pressure_node')


class ManifoldSpec:
    """Geometrie d'un distributeur ou d'un collecteur.

    kind          'distributor' (un entrant, N sortants) ou 'collector'
    d_header      diametre interieur du collecteur, m
    positions     abscisse de chaque piquage le long du collecteur, m
    d_taps        diametre interieur des piquages, m (un nombre, ou un par
                  piquage)
    feed_position abscisse du raccord principal (alimentation du
                  distributeur, depart du collecteur), m. Defaut : 0.0
    roughness     rugosite absolue du collecteur, m. Defaut 0,046 mm, celui de
                  `PipeElement` (acier du commerce)
    model         'detailed' ou 'pressure_node'
    tap_zeta      perte d'entree par piquage du modele 'pressure_node',
                  rapportee a la vitesse dans le piquage. 0 = noeud pur.
    correlation   'idelchik' (defaut) ou 'legacy', transmis aux tes
    """

    def __init__(self, kind, d_header, positions, d_taps, feed_position=0.0,
                 roughness=0.046e-3, model='detailed', tap_zeta=0.0,
                 correlation='idelchik'):
        if kind not in KINDS:
            raise ValueError("kind doit valoir %s, recu %r"
                             % (" ou ".join(KINDS), kind))
        if model not in MODELS:
            raise ValueError("model doit valoir %s, recu %r"
                             % (" ou ".join(MODELS), model))
        self.kind, self.model = kind, model
        self.d_header = float(d_header)
        if not self.d_header > 0:
            raise ValueError("d_header doit etre positif, recu %r" % (d_header,))
        self.positions = [float(x) for x in positions]
        n = len(self.positions)
        if n < 1:
            raise ValueError("un collecteur a au moins un piquage")
        try:
            taps = [float(d) for d in d_taps]
        except TypeError:
            taps = [float(d_taps)] * n
        if len(taps) != n:
            raise ValueError("%d diametres de piquage pour %d positions"
                             % (len(taps), n))
        if not all(d > 0 for d in taps):
            raise ValueError("les diametres de piquage doivent etre positifs")
        self.d_taps = taps
        self.feed_position = float(feed_position)
        self.roughness = float(roughness)
        self.tap_zeta = float(tap_zeta)
        if self.tap_zeta < 0:
            raise ValueError("tap_zeta ne peut pas etre negatif")
        self.correlation = correlation

    @property
    def n(self):
        return len(self.positions)

    def runs(self):
        """Piquages ranges par COTE du raccord principal.

        Rend deux listes d'indices, chacune ordonnee du plus proche au plus
        lointain du raccord : (cote des abscisses croissantes, cote des
        abscisses decroissantes). Un piquage a l'abscisse du raccord est
        range du premier cote.
        """
        up = sorted((i for i, x in enumerate(self.positions)
                     if x >= self.feed_position),
                    key=lambda i: self.positions[i])
        down = sorted((i for i, x in enumerate(self.positions)
                       if x < self.feed_position),
                      key=lambda i: -self.positions[i])
        return up, down

    @property
    def feed_split_unmodelled(self):
        """Vrai si le raccord principal debite des DEUX cotes (modele
        detaille) : la perte de ce partage n'est pas calculee."""
        up, down = self.runs()
        return self.model == 'detailed' and bool(up) and bool(down)


def _numbers(text):
    return [float(t) for t in str(text or '').replace(';', ',').split(',')
            if t.strip() != '']


def spec_from_fields(fields):
    """`ManifoldSpec` depuis les champs de saisie d'un noeud (dictionnaire de
    textes). Commun au noeud PyqtSimulator et au traducteur du solveur nodal :
    un seul cablage parametres -> geometrie, donc pas de derive entre les deux.

    Champs : `choice_kind` ('Distributeur' | 'Collecteur'), `choice_model`
    ('Détaillé' | 'Nœud de pression'), `dmm` (diametre du collecteur, mm),
    `positions` (abscisses des piquages, m), `dtaps` (diametre(s) des
    piquages, mm : un nombre ou un par piquage), `feed` (abscisse du raccord
    principal, m), `rough` (rugosite, mm), `tapzeta`.
    """
    def num(key, default):
        try:
            return float(str(fields.get(key, default)).replace(',', '.'))
        except (TypeError, ValueError):
            return float(default)

    kind_text = str(fields.get('choice_kind', fields.get('kind', 'Distributeur')))
    kind = 'collector' if kind_text.strip().lower().startswith('coll') else 'distributor'
    model_text = str(fields.get('choice_model', fields.get('model', 'Détaillé')))
    model = ('pressure_node' if 'pression' in model_text.lower()
             or model_text == 'pressure_node' else 'detailed')
    positions = _numbers(fields.get('positions', ''))
    if not positions:
        raise ValueError("collecteur : aucune abscisse de piquage (champ "
                         "« positions », en m, separees par des virgules)")
    taps = [d / 1000.0 for d in _numbers(fields.get('dtaps', ''))]
    if not taps:
        raise ValueError("collecteur : diametre des piquages manquant (mm)")
    if len(taps) == 1:
        taps = taps * len(positions)
    return ManifoldSpec(kind, num('dmm', 0.0) / 1000.0, positions, taps,
                        feed_position=num('feed', 0.0),
                        roughness=num('rough', 0.046) / 1000.0,
                        model=model, tap_zeta=num('tapzeta', 0.0))


def manifold_summary(spec, ports, res):
    """Grandeurs d'un collecteur dans un regime resolu (dictionnaire)."""
    flows = [res.flows[b] for b in ports.tap_branches]
    m_total = sum(flows)
    mean = m_total / spec.n if spec.n else 0.0
    area = math.pi * spec.d_header ** 2 / 4.0
    p_taps = [res.pressures[t] for t in ports.taps]
    # Pression DANS le collecteur au droit de chaque piquage : c'est son
    # etendue qui dit si le collecteur pese sur la repartition. La pression au
    # piquage, elle, porte en plus la perte d'entree, qui depend du debit que
    # le circuit branche laisse passer.
    p_header = [res.pressures[j] for j in ports.junctions]
    return {
        'tap_flows': flows,
        'tap_flows_m3h': [m / res.rho * 3600.0 for m in flows],
        'tap_pressures': p_taps,
        'mass_flow': m_total,
        'pressure': res.pressures[ports.feed],
        'velocity_header': m_total / (res.rho * area),
        'maldistribution': (max(abs(m - mean) for m in flows) / abs(mean)
                            if mean else None),
        'header_pressures': p_header,
        'pressure_spread': max(p_header) - min(p_header),
        'feed_split_unmodelled': spec.feed_split_unmodelled,
        'kind': spec.kind, 'model': spec.model, 'n_taps': spec.n,
    }


class ManifoldPorts:
    """Ce que `add_manifold` a cree dans le reseau."""

    def __init__(self, name, spec, feed, taps, tap_branches, header_branches,
                 junctions=None):
        self.name, self.spec = name, spec
        # noeud du COLLECTEUR au droit de chaque piquage (avant la perte
        # d'entree dans le piquage) ; le raccord lui-meme en modele « noeud
        # de pression »
        self.junctions = list(junctions) if junctions else [feed] * len(taps)
        self.feed = feed                        # noeud du raccord principal
        self.taps = taps                        # noeud de chaque piquage
        self.tap_branches = tap_branches        # branche de chaque piquage
        self.header_branches = header_branches  # troncons du collecteur


def add_manifold(net, name, spec):
    """Ajoute un distributeur / collecteur a un `HydraulicNetwork`.

    Cree les noeuds et les branches INTERNES et rend un `ManifoldPorts` : le
    reste du reseau se branche sur `ports.feed` (raccord principal) et sur
    `ports.taps[i]` (piquage i, dans l'ordre de `spec.positions`).

    Sens des branches : celui de l'ecoulement NOMINAL (du raccord vers les
    piquages pour un distributeur, l'inverse pour un collecteur). Un debit
    inverse reste solvable -- les elements rendent une perte signee -- mais
    les coefficients de te sont alors ceux du sens nominal.
    """
    from ThermodynamicCycles.Hydraulic.network import (
        FunctionElement, LocalLossElement, PipeElement, TeeElement)

    dist = spec.kind == 'distributor'
    feed = '%s:raccord' % name
    net.add_node(feed)
    taps = ['%s:piquage%d' % (name, i + 1) for i in range(spec.n)]
    for t in taps:
        net.add_node(t)
    tap_branches = ['%s:b%d' % (name, i + 1) for i in range(spec.n)]
    header_branches = []
    junction_of = {}

    def link(bname, near, far, elements):
        """Branche orientee dans le sens nominal ; `near` est cote raccord."""
        if not elements:
            elements = [FunctionElement(lambda m, rho, mu: 0.0, 'liaison')]
        if dist:
            net.add_branch(bname, near, far, elements)
        else:
            net.add_branch(bname, far, near, elements)

    if spec.model == 'pressure_node':
        for i in range(spec.n):
            link(tap_branches[i], feed, taps[i],
                 [LocalLossElement(spec.tap_zeta, spec.d_taps[i],
                                   name='%s entree piquage %d' % (name, i + 1))])
        return ManifoldPorts(name, spec, feed, taps, tap_branches,
                             header_branches)

    for side, run in zip(('a', 'b'), spec.runs()):
        prev_node, prev_x = feed, spec.feed_position
        segments = []                   # (branche, elements) du raccord vers le bout
        junctions = []
        for rank, i in enumerate(run):
            jn = '%s:j%d' % (name, i + 1)
            net.add_node(jn)
            junction_of[i] = jn
            sname = '%s:t%s%d' % (name, side, rank + 1)
            length = abs(spec.positions[i] - prev_x)
            elements = []
            if length > 0.0:
                elements.append(PipeElement(
                    length, spec.d_header, spec.roughness,
                    name='%s troncon %s%d' % (name, side, rank + 1)))
            segments.append((sname, prev_node, jn, elements))
            junctions.append((i, jn))
            prev_node, prev_x = jn, spec.positions[i]

        # tes : a la jonction k, `common` est le troncon cote raccord,
        # `straight` le troncon suivant (absent au dernier piquage).
        for k, (i, jn) in enumerate(junctions):
            common = segments[k][0]
            straight = segments[k + 1][0] if k + 1 < len(segments) else None
            if dist:
                side_el = TeeElement('diverging_side', spec.d_header, common,
                                     tap_branches[i], spec.d_taps[i],
                                     correlation=spec.correlation,
                                     straight=straight)
                if straight is not None:
                    segments[k + 1][3].insert(0, TeeElement(
                        'diverging_straight', spec.d_header, common,
                        tap_branches[i], spec.d_taps[i],
                        correlation=spec.correlation, straight=straight))
            else:
                side_el = TeeElement('converging_side', spec.d_header, common,
                                     tap_branches[i], spec.d_taps[i],
                                     correlation=spec.correlation,
                                     straight=straight)
                if straight is not None:
                    segments[k + 1][3].append(TeeElement(
                        'converging_straight', spec.d_header, common,
                        tap_branches[i], spec.d_taps[i],
                        correlation=spec.correlation, straight=straight))
            link(tap_branches[i], jn, taps[i], [side_el])
        for sname, near, far, elements in segments:
            link(sname, near, far, elements)
            header_branches.append(sname)

    return ManifoldPorts(name, spec, feed, taps, tap_branches, header_branches,
                         [junction_of[i] for i in range(spec.n)])


def idelchik_supply_header_zeta(a1):
    """Resistance totale d'un collecteur de DISTRIBUTION a section constante.

    Idel'chik, *Handbook of Hydraulic Resistance*, 4e ed., Diagramme 7.40,
    p.567 : zeta = dp / (rho.w_in^2 / 2) = 2,63 - 0,54.A1', pour
    0,9 <= A1' <= 2,6, K1 < 0,3 (section constante : K1 = 0), piquages a 90
    degres, L/Dh < 150 et Re >= 1e4, ou

        A1' = f / sqrt(0,6 + (fs/fa)^2 + zeta_sec + zeta_app)
        f   = n.fs / F_in

    Hors de 0,9 <= A1' <= 2,6 la formule n'est pas donnee : la fonction leve.
    Sert de POINT DE COMPARAISON au modele assemble, pas de modele.
    """
    cite('idelchik', chapter=7, table='Diagram 7.40', page='567')
    a1 = float(a1)
    if not 0.9 <= a1 <= 2.6:
        raise ValueError(
            "Idel'chik Diag. 7.40 : formule donnee pour 0,9 <= A1' <= 2,6, "
            "recu %.4g" % a1)
    return 2.63 - 0.54 * a1


#: Diagramme 7.40 p. 567, table « Values of zeta », K1 = 0, L/Dh.in = 5-10.
ZETA_TABLE_7_40_K1_0_LD_5_10 = (
    (0.4, 2.40), (0.6, 2.10), (0.8, 2.00), (1.0, 1.80), (1.2, 1.65), (1.4, 1.60),
    (1.6, 1.50), (1.8, 1.38), (2.0, 1.30), (2.2, 1.20), (2.4, 1.13), (2.6, 1.07))


def idelchik_supply_header_zeta_table(a1, l_over_dh):
    """zeta d'un distributeur a section constante, lu dans la TABLE imprimee
    du Diagramme 7.40 (Idel'chik 2008, p. 567), ligne K1 = 0, L/Dh.in = 5-10,
    interpolee lineairement en A1' (0,4 a 2,6). Les lignes L/Dh 60 et 120 ne
    sont pas reprises : hors de 5 <= L/Dh <= 10, la fonction leve plutot que
    d'extrapoler. Point de comparaison, pas modele."""
    cite('idelchik', chapter=7, table='Diagram 7.40', page='567')
    a1, ld = float(a1), float(l_over_dh)
    if not 5.0 <= ld <= 10.0:
        raise ValueError("Idel'chik Diag. 7.40 : ligne L/Dh 5-10 seulement, "
                         "recu L/Dh = %.4g" % ld)
    pts = ZETA_TABLE_7_40_K1_0_LD_5_10
    if not pts[0][0] <= a1 <= pts[-1][0]:
        raise ValueError("Idel'chik Diag. 7.40 : table donnee pour "
                         "0,4 <= A1' <= 2,6, recu %.4g" % a1)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= a1 <= x1:
            return y0 + (a1 - x0) / (x1 - x0) * (y1 - y0)


def idelchik_header_characteristic(n, d_tap, d_header, zeta_branch=0.0,
                                   area_ratio_outlet=1.0):
    """Caracteristique A1' du Diagramme 7.40 (Idel'chik, p.567).

    `zeta_branch` = zeta_sec + zeta_app, rapporte a la vitesse dans le
    piquage ; `area_ratio_outlet` = fs/fa (section du piquage sur section de
    sortie de la branche).
    """
    f_bar = n * (float(d_tap) / float(d_header)) ** 2
    return f_bar / math.sqrt(0.6 + float(area_ratio_outlet) ** 2
                             + float(zeta_branch))


class Object:
    """Distributeur / collecteur ISOLE, charge par une resistance par piquage.

    Sert a etudier un collecteur seul : chaque piquage debouche, a travers une
    resistance `tap_load_zeta[i]` (rapportee a la vitesse dans le piquage),
    sur une pression commune `P_taps`. Le raccord principal recoit soit un
    debit (`F`, kg/s), soit une pression (`P_feed`, Pa).

    Dans un vrai reseau, utiliser `add_manifold` : ce sont les circuits
    branches sur les piquages qui font la repartition.
    """

    INTERFACE = {
        'titre': 'Collecteur de distribution',
        'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'spec', 'l': 'Description du collecteur', 'u': '-', 'defaut': None},
            {'k': 'fluid', 'l': 'Fluide', 'u': '-', 'defaut': 'water'},
            {'k': 'T_K', 'l': 'Température', 'u': 'K', 'defaut': 293.15},
            {'k': 'P_taps', 'l': "Pression commune à l'aval des piquages", 'u': 'Pa', 'defaut': 100000.0},
            {'k': 'F', 'l': 'Débit au raccord principal', 'u': 'kg/s', 'defaut': None},
            {'k': 'P_feed', 'l': 'Pression au raccord principal (alternative au débit)', 'u': 'Pa', 'defaut': None},
            {'k': 'tap_load_zeta', 'l': 'Coefficient de charge des piquages', 'u': '-', 'defaut': None},
        ],
        'choix': [],
        'resultats': [
            {'k': 'tap_flows', 'l': 'Débits des piquages', 'u': 'kg/s'},
            {'k': 'tap_pressures', 'l': "Pressions à l'entrée des piquages", 'u': 'Pa'},
            {'k': 'dp_total', 'l': 'Perte de charge totale', 'u': 'Pa'},
            {'k': 'zeta_total', 'l': 'Coefficient de perte de charge global', 'u': '-'},
            {'k': 'maldistribution', 'l': 'Mauvaise répartition', 'u': '-'},
            {'k': 'velocity_header', 'l': 'Vitesse au raccord principal', 'u': 'm/s'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.spec = None
        self.fluid = 'water'
        self.T_K = 293.15
        self.P_taps = 1.0e5         # Pa, pression commune a l'aval des charges
        self.F = None               # kg/s au raccord principal
        self.P_feed = None          # Pa au raccord principal (alternative a F)
        self.tap_load_zeta = None   # un par piquage, ou un nombre
        # sorties
        self.tap_flows = None       # kg/s, dans l'ordre des piquages
        self.tap_pressures = None   # Pa, a l'entree de chaque piquage
        self.dp_total = None        # Pa, raccord -> pression commune
        self.zeta_total = None      # dp_total / (rho.w_in^2/2)
        self.maldistribution = None # max |m_i - moyenne| / moyenne
        self.velocity_header = None # m/s au raccord principal
        self.converged = None
        self.residual = None
        self.feed_split_unmodelled = None
        self.df = None

    def calculate(self):
        from ThermodynamicCycles.Hydraulic.network import (
            HydraulicNetwork, LocalLossElement)
        from ThermodynamicCycles.results_frame import stamp
        stamp(self)
        spec = self.spec
        if spec is None:
            raise ValueError("Manifold : `spec` (ManifoldSpec) est requis")
        if (self.F is None) == (self.P_feed is None):
            raise ValueError("Manifold : donner `F` (kg/s) OU `P_feed` (Pa) "
                             "au raccord principal, pas les deux ni aucun")
        try:
            loads = [float(z) for z in self.tap_load_zeta]
        except TypeError:
            if self.tap_load_zeta is None:
                raise ValueError(
                    "Manifold : `tap_load_zeta` est requis (resistance de ce "
                    "qui est branche sur chaque piquage). Sans charge, la "
                    "repartition n'est pas determinee.")
            loads = [float(self.tap_load_zeta)] * spec.n
        if len(loads) != spec.n:
            raise ValueError("%d charges pour %d piquages" % (len(loads), spec.n))

        dist = spec.kind == 'distributor'
        net = HydraulicNetwork(fluid=self.fluid, T_K=self.T_K)
        ports = add_manifold(net, 'c', spec)
        net.add_node('commun', fixed_pressure=float(self.P_taps))
        for i, tap in enumerate(ports.taps):
            el = [LocalLossElement(loads[i], spec.d_taps[i],
                                   name='charge piquage %d' % (i + 1))]
            if dist:
                net.add_branch('charge%d' % (i + 1), tap, 'commun', el)
            else:
                net.add_branch('charge%d' % (i + 1), 'commun', tap, el)
        feed = net.nodes[ports.feed]
        if self.P_feed is not None:
            feed.fixed_pressure = float(self.P_feed)
        else:
            feed.demand = -float(self.F) if dist else float(self.F)
        total = abs(self.F) if self.F is not None else None
        res = net.solve(initial_flow=(total / spec.n) if total else 0.5)

        flows = [res.flows['charge%d' % (i + 1)] for i in range(spec.n)]
        self.tap_flows = flows
        self.tap_pressures = [res.pressures[t] for t in ports.taps]
        m_total = sum(flows)
        area = math.pi * spec.d_header ** 2 / 4.0
        self.velocity_header = m_total / (res.rho * area)
        self.dp_total = abs(res.pressures[ports.feed] - float(self.P_taps))
        q = 0.5 * res.rho * self.velocity_header ** 2
        self.zeta_total = self.dp_total / q if q > 0 else None
        mean = m_total / spec.n
        self.maldistribution = (max(abs(m - mean) for m in flows) / abs(mean)
                                if mean else None)
        self.converged = bool(res.converged)
        self.residual = res.residual_max
        self.feed_split_unmodelled = spec.feed_split_unmodelled
        self.result = res
        self.df = pd.DataFrame(
            {'Manifold': [self.Timestamp, spec.kind, spec.model, spec.n,
                          m_total, self.velocity_header, self.dp_total,
                          self.zeta_total, self.maldistribution,
                          self.converged, self.feed_split_unmodelled]},
            index=['Timestamp', 'kind', 'model', 'n_taps', 'F_total_kgs',
                   'V_header_ms', 'dp_total_Pa', 'zeta_total',
                   'maldistribution', 'converged', 'feed_split_unmodelled'])
        return self
