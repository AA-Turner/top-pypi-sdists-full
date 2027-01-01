# -*- coding: utf-8 -*-
"""
FlowsheetSolver — POC du moteur de flowsheet (Roadmap Lot 1).

Objectif : passer de l'itération MANUELLE des recyclages (cf. test_chiller.py, où
l'utilisateur enchaîne à la main `calculate()` + `Fluid_connect()` + une reconnexion
finale) à un moteur qui, pour un graphe de composants quelconque :

  1. construit le graphe orienté des unités et de leurs connexions ;
  2. détecte AUTOMATIQUEMENT les boucles de recyclage (composantes cycliques) ;
  3. choisit un flux de coupure (« tear stream ») par boucle ;
  4. calcule une séquence de résolution (tri topologique du graphe décyclé) ;
  5. itère jusqu'à convergence avec accélération de Wegstein (repli substitution directe).

PRINCIPE DE NON-RÉGRESSION (cf. ROADMAP §0) :
  - AUCUNE modification des composants existants ni de FluidPort / Connect.
  - Le moteur RÉUTILISE `Fluid_connect` pour propager les flux et appelle les
    `.calculate()` existants. Il se place STRICTEMENT au-dessus de l'existant.

Dépendance : networkx (déjà présent dans setup.py).

VALIDATION (09/12/2026, VA79) -- par des cycles PUBLIÉS bouclés par le solveur
(aucun exemple publié d'algorithme de coupure seul n'est détenu : Westerberg
1979 non détenu) :
* Moran & Shapiro 2003 (``moran_2003``), Ex. 8.1-8.2 (Rankine), 8.3
  (resurchauffe), 8.4 p. 204-206 (réchauffeur ouvert, boucle avec division
  et mélange : y = 0,1966 à 3e-4, rendement 0,369 à 1e-3, résidu de
  coupure < 1e-10 mesuré, plus d'une itération) ;
  test/Reference/test_moran_2003_cycles_assembles.py ;
* Gicquel, *Energy Systems* 2021 (``gicquel_2021``), Fig. 10.5 p. 269 :
  cycle vapeur d'un cycle combiné, enthalpies des états à 0,1-5 kJ/kg,
  puissances des échangeurs à 0,1-1 % ;
  test/Reference/test_gicquel_cycle_combine_fig_10_5.py.
Limite déclarée inchangée : la composition n'est pas itérée (CLAUDE.md,
« Recyclages »).
"""

import networkx as nx

from ThermodynamicCycles.Connect import Fluid_connect


#: Variables de coupure (2026-11-09). L'enthalpie SEULE ne suffisait pas : un
#: debit ou une pression qui derive le long de la boucle n'etait ni itere ni
#: mesure -- piege « Recyclages » de CLAUDE.md.
TEAR_VARIABLES = ("F", "P", "h")


class FlowsheetSolver:
    """Moteur d'orchestration séquentiel-modulaire avec convergence des recyclages.

    Exemple minimal ::

        solver = FlowsheetSolver()
        solver.add_unit("EVAP", EVAP)
        solver.add_unit("COMP", COMP)
        solver.connect("EVAP", "Outlet", "COMP", "Inlet")
        ...
        solver.connect("DET", "Outlet", "EVAP", "Inlet")   # recyclage
        report = solver.solve()
    """

    def __init__(self, tol=1e-6, max_iter=50, acceleration="wegstein", verbose=False):
        self.units = {}          # name -> objet composant (avec .calculate())
        self.connections = []    # dicts {src, src_port, dst, dst_port}
        self.tol = tol           # tolérance sur le résidu relatif max de F, P et h aux coupures
        self.max_iter = max_iter
        self.acceleration = acceleration  # "wegstein" ou "direct"
        self.verbose = verbose

        # remplis par solve()
        self.tear_streams = []   # connexions retenues comme flux de coupure
        self.sequence = []       # ordre de calcul (noms d'unités)
        self.history = []        # historique du résidu relatif max par itération
        self._prev = {}          # id(connexion) -> (x_prev, g_prev) pour Wegstein

    # ------------------------------------------------------------------ API
    def add_unit(self, name, obj):
        """Enregistre un composant existant sous un nom."""
        if name in self.units:
            raise ValueError("Unité déjà déclarée : %s" % name)
        self.units[name] = obj
        return obj

    def connect(self, src, src_port, dst, dst_port):
        """Déclare qu'un port de sortie alimente un port d'entrée aval.

        `src.<src_port>`  ->  `dst.<dst_port>`  (ex. "EVAP","Outlet","COMP","Inlet").
        """
        for n in (src, dst):
            if n not in self.units:
                raise ValueError("Unité inconnue dans connect() : %s" % n)
        self.connections.append(
            {"src": src, "src_port": src_port, "dst": dst, "dst_port": dst_port}
        )

    # --------------------------------------------------- analyse de graphe
    def _build_graph(self):
        g = nx.DiGraph()
        g.add_nodes_from(self.units)
        for i, c in enumerate(self.connections):
            g.add_edge(c["src"], c["dst"], idx=i)
        return g

    def _cycle_edges(self, cycle):
        """Arêtes (u, v) d'un cycle donné sous forme de liste ordonnée de nœuds."""
        return [(cycle[i], cycle[(i + 1) % len(cycle)]) for i in range(len(cycle))]

    def _choose_tear_edge(self, cycle):
        """Choisit l'arête de coupure d'un cycle.

        Heuristique : privilégier l'arête dont le port de DESTINATION possède déjà une
        estimation d'enthalpie (`h` non nul) — càd une initialisation posée par
        l'utilisateur. Couper là fait démarrer la séquence sur une unité qui définit
        elle-même sa pression (ex. l'évaporateur), ce qui évite les pressions
        indéterminées en tête de séquence. À défaut, on coupe l'arête de bouclage.
        """
        edges = self._cycle_edges(cycle)
        best, best_score = None, None
        for (u, v) in edges:
            conn = next((c for c in self.connections
                         if c["src"] == u and c["dst"] == v), None)
            if conn is None:
                continue
            dst_port = self._port(conn["dst"], conn["dst_port"])
            has_guess = getattr(dst_port, "h", None) is not None
            score = 0 if has_guess else 1     # plus petit = préférable
            if best_score is None or score < best_score:
                best, best_score = (u, v), score
        return best if best is not None else (cycle[-1], cycle[0])

    def _find_tears_and_sequence(self):
        """Détecte les recyclages, coupe des arêtes jusqu'à obtenir un DAG,
        puis renvoie (séquence de calcul, connexions de coupure)."""
        graph = self._build_graph()
        work = graph.copy()
        torn_edges = []

        # Coupe gloutonne : tant qu'il reste un cycle, on coupe une arête choisie.
        while not nx.is_directed_acyclic_graph(work):
            cycle = next(nx.simple_cycles(work))      # liste de nœuds du cycle
            u, v = self._choose_tear_edge(cycle)
            work.remove_edge(u, v)
            torn_edges.append((u, v))

        order = list(nx.topological_sort(work))

        # retrouve les dicts de connexion correspondant aux arêtes coupées
        tear_conns = []
        for (u, v) in torn_edges:
            for c in self.connections:
                if c["src"] == u and c["dst"] == v and c not in tear_conns:
                    tear_conns.append(c)
                    break

        self.sequence = order
        self.tear_streams = tear_conns
        return order, tear_conns

    # ------------------------------------------------------------- helpers
    def _port(self, unit_name, port_name):
        return getattr(self.units[unit_name], port_name)

    def _wegstein(self, cid, xk, gk):
        """Renvoie la prochaine estimation de la variable de coupure.

        Wegstein : x_{k+1} = q*x_k + (1-q)*g_k, avec q = s/(s-1) et
        s = (g_k - g_{k-1}) / (x_k - x_{k-1}). Repli substitution directe (x=g_k)
        à la première itération. q borné pour la stabilité.
        """
        if self.acceleration == "wegstein" and cid in self._prev:
            xprev, gprev = self._prev[cid]
            denom = xk - xprev
            if abs(denom) > 1e-12:
                s = (gk - gprev) / denom
                q = s / (s - 1.0) if abs(s - 1.0) > 1e-12 else 0.0
                q = max(min(q, 0.9), -5.0)   # bornage anti-divergence
            else:
                q = 0.0
            x_next = q * xk + (1.0 - q) * gk
        else:
            x_next = gk  # substitution directe
        self._prev[cid] = (xk, gk)
        return x_next

    # --------------------------------------------------------------- solve
    def solve(self):
        """Résout le flowsheet. Renvoie un rapport de convergence (dict)."""
        order, tears = self._find_tears_and_sequence()

        incoming = {name: [] for name in self.units}
        for c in self.connections:
            incoming[c["dst"]].append(c)
        tear_ids = {id(c) for c in tears}

        # Estimation initiale des flux de coupure = valeur courante côté destination
        # (permet de reprendre une initialisation posée par l'utilisateur, cf. EVAP.Inlet.h).
        # F, P, h : une variable non renseignee cote destination (None) est
        # prise du premier balayage -- residu infini a cette iteration, donc
        # jamais une convergence d'office. L'enthalpie, elle, est requise : sans
        # elle aucune unite de la boucle ne peut etre calculee.
        guesses = {}
        for c in tears:
            dst_port = self._port(c["dst"], c["dst_port"])
            if dst_port.h is None:
                raise ValueError(
                    "FlowsheetSolver : estimation initiale requise pour la coupure "
                    "%s.%s -> %s.%s : renseigner %s.%s.h (enthalpie, J/kg)."
                    % (c["src"], c["src_port"], c["dst"], c["dst_port"],
                       c["dst"], c["dst_port"]))
            for var in TEAR_VARIABLES:
                guesses[(id(c), var)] = getattr(dst_port, var, None)

        self.history = []
        self._prev = {}

        if self.verbose:
            print("Séquence de calcul :", " -> ".join(order))
            print("Flux de coupure :",
                  ", ".join("%s.%s->%s.%s" % (c["src"], c["src_port"], c["dst"], c["dst_port"])
                            for c in tears) or "(aucun — pas de recyclage)")

        converged = (len(tears) == 0)
        it = 0
        for it in range(1, self.max_iter + 1):
            # 1) injecte l'estimation courante côté destination des coupures
            for c in tears:
                dst_port = self._port(c["dst"], c["dst_port"])
                for var in TEAR_VARIABLES:
                    if guesses[(id(c), var)] is not None:
                        setattr(dst_port, var, guesses[(id(c), var)])

            # 2) balayage des unités dans l'ordre
            for name in order:
                # propagation des entrées NON coupées (Fluid_connect: dst <- src)
                for c in incoming[name]:
                    if id(c) in tear_ids:
                        continue  # entrée coupée : déjà initialisée par l'estimation
                    Fluid_connect(self._port(c["dst"], c["dst_port"]),
                                  self._port(c["src"], c["src_port"]))
                # avant de calculer une unité SOURCE d'une coupure, on fixe la pression
                # du flux coupé depuis la destination (la pression du recyclage est
                # définie en aval, ex. la BP de l'évaporateur pour le détendeur).
                for c in tears:
                    if c["src"] == name:
                        dst_port = self._port(c["dst"], c["dst_port"])
                        if dst_port.P is not None:
                            self._port(c["src"], c["src_port"]).P = dst_port.P
                self.units[name].calculate()

            # 3) résidus g(x) lus au port SOURCE de chaque coupure
            max_res = 0.0
            g_values = {}
            for c in tears:
                src_port = self._port(c["src"], c["src_port"])
                for var in TEAR_VARIABLES:
                    key = (id(c), var)
                    g_val = getattr(src_port, var, None)
                    g_values[key] = g_val
                    if g_val is None:
                        continue              # variable que la boucle ne porte pas
                    x_val = guesses[key]
                    if x_val is None:
                        max_res = float("inf")   # pas encore d'estimation
                        continue
                    denom = abs(g_val) + 1e-9
                    max_res = max(max_res, abs(g_val - x_val) / denom)
            self.history.append(max_res)

            if self.verbose:
                print("[iter %d] residu relatif max = %.3e" % (it, max_res))

            if len(tears) == 0 or max_res < self.tol:
                converged = True
                break

            # 4) mise à jour des estimations (Wegstein / substitution directe)
            for c in tears:
                for var in TEAR_VARIABLES:
                    key = (id(c), var)
                    if g_values[key] is None:
                        continue
                    if guesses[key] is None:
                        guesses[key] = g_values[key]          # substitution directe
                    else:
                        guesses[key] = self._wegstein(key, guesses[key], g_values[key])

        # Invariant n.3 de CLAUDE.md : un flowsheet SANS coupure n'a aucune
        # equation de point fixe a satisfaire -- il est resolu par construction
        # en un balayage. Mais il ne MESURE aucun residu : le rapporter a `0.0`
        # affichait un residu nul qui n'avait jamais ete calcule.
        report = {
            "converged": bool(converged),
            "criterion": (
                "max_relative_tear_residual_F_P_h" if tears
                else "no_tear_stream"
            ),
            "iterations": it,
            "residual": (self.history[-1] if (tears and self.history) else None),
            "sequence": order,
            "tears": [(c["src"], c["dst"]) for c in tears],
            "tear_variables": TEAR_VARIABLES,
            "history": list(self.history),
        }
        if not converged:
            residu = report["residual"]
            report["message"] = ("Non convergé après %d itérations (residu=%s). "
                                 "Augmenter max_iter ou revoir l'initialisation."
                                 % (self.max_iter,
                                    "non mesuré" if residu is None
                                    else "%.3e" % residu))
        elif not tears:
            report["message"] = ("Séquentiel pur : aucun flux de coupure, donc "
                                 "aucun résidu de recyclage à mesurer.")
        return report
