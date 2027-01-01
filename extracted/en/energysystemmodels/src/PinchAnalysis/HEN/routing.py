"""Tracé des lignes d'une implantation : Manhattan (défaut) ou chemins IMPOSÉS par l'usine.

La distance de Manhattan 3D suppose un routage orthogonal libre, sans obstacle. Dans une
usine existante, les lignes suivent des racks et des passages qui existent déjà, et
contournent les zones interdites (ATEX, hygiène, voiries). Ce module laisse l'utilisateur
décrire ces chemins ; le solveur et la loi de coût restent les mêmes, seule la longueur
de ligne change.

Quatre modèles, à passer à ``PlantLayout(routing=...)`` ou ``build_layout(routing=...)`` :

* :class:`ImposedPaths` — **le cas courant d'une usine existante** : l'utilisateur décrit
  le chemin réel de QUELQUES branches source → puits (suite de points 3D le long des
  racks existants, ou longueur relevée) ; ce chemin s'impose à cette branche seule, et
  toutes les autres paires restent libres, en Manhattan (ou selon ``fallback``).

* :class:`RackGraph` — graphe des chemins existants : nœuds 3D (piquages de rack,
  traversées de mur...) et arêtes AUTORISÉES, avec un facteur de longueur par arête
  (passage difficile). La longueur entre deux courants = descente du courant à son nœud
  d'accès + plus court chemin (Dijkstra) + descente au nœud d'accès de l'autre. Une zone
  interdite se décrit en n'y mettant aucune arête.
* :class:`DistanceMatrix` — distances relevées sur plan, fournies paire par paire.
* :class:`DetourFactor` — Manhattan multipliée par un facteur de détour, global ou par
  paire (détour non uniforme).
* :class:`Obstacles` — bâtiments rectangulaires (:class:`Building`) que les lignes
  contournent : plus court chemin de Manhattan hors des bâtiments (grille de Hanan +
  Dijkstra, exact), avec piquage par une façade pour les équipements intérieurs.

Chaque modèle rend une distance ALLER ; l'aller-retour reste ``PipingCostParams.round_trip``.
Une paire non couverte est une erreur (`InvalidLayoutError`), jamais un repli silencieux sur
Manhattan.
"""

from __future__ import annotations

import heapq
import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

Coord = tuple[float, float, float]


def _manhattan(a: Coord, b: Coord) -> float:
    return sum(abs(x - y) for x, y in zip(a, b, strict=True))


def _err(msg: str) -> Exception:
    from .layout import InvalidLayoutError

    return InvalidLayoutError(msg)


def _pair_key(a: str, b: str) -> tuple[str, str]:
    return (a, b) if a <= b else (b, a)


@dataclass(frozen=True)
class RackGraph:
    """Chemins existants de l'usine.

    Parameters
    ----------
    nodes
        ``{nom: (x, y, z)}`` [m] des nœuds du réseau de racks.
    edges
        Arêtes autorisées ``(a, b)`` ou ``(a, b, facteur)`` ; longueur = Manhattan entre
        les deux nœuds × ``facteur`` (défaut 1 ; > 1 pour un passage plus long que son
        tracé orthogonal, une traversée coûteuse...). Non orientées.
    access
        ``{courant: nœud}`` : nœud par lequel le courant rejoint les racks. Défaut : le
        nœud le plus proche (Manhattan) de la position du courant.
    """

    nodes: Mapping[str, Coord]
    edges: Iterable[tuple[Any, ...]]
    access: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        nodes = {str(k): tuple(float(v) for v in xyz) for k, xyz in self.nodes.items()}
        if not nodes:
            raise _err("RackGraph : aucun nœud")
        adj: dict[str, list[tuple[str, float]]] = {n: [] for n in nodes}
        for e in self.edges:
            if len(e) not in (2, 3):
                raise _err(f"RackGraph : arête illisible {e!r} (attendu (a, b) ou (a, b, facteur))")
            a, b = str(e[0]), str(e[1])
            f = float(e[2]) if len(e) == 3 else 1.0
            for n in (a, b):
                if n not in nodes:
                    raise _err(f"RackGraph : arête {a}-{b} vers un nœud inconnu {n!r}")
            if not math.isfinite(f) or f <= 0:
                raise _err(f"RackGraph : facteur de l'arête {a}-{b} doit être > 0 (reçu {f!r})")
            w = _manhattan(nodes[a], nodes[b]) * f
            adj[a].append((b, w))
            adj[b].append((a, w))
        for s, n in self.access.items():
            if n not in nodes:
                raise _err(f"RackGraph : accès de {s!r} vers un nœud inconnu {n!r}")
        object.__setattr__(self, "nodes", nodes)
        object.__setattr__(self, "_adj", adj)
        object.__setattr__(self, "_sp_cache", {})

    def _access_node(self, name: str, pos: Coord) -> str:
        if name in self.access:
            return self.access[name]
        return min(self.nodes, key=lambda n: (_manhattan(pos, self.nodes[n]), n))

    def _shortest(self, src: str) -> dict[str, float]:
        cache = self._sp_cache  # type: ignore[attr-defined]
        if src not in cache:
            dist = {src: 0.0}
            heap = [(0.0, src)]
            while heap:
                d, u = heapq.heappop(heap)
                if d > dist.get(u, math.inf):
                    continue
                for v, w in self._adj[u]:  # type: ignore[attr-defined]
                    nd = d + w
                    if nd < dist.get(v, math.inf):
                        dist[v] = nd
                        heapq.heappush(heap, (nd, v))
            cache[src] = dist
        return cache[src]

    def path_detail(self, name_a: str, pos_a: Coord, name_b: str, pos_b: Coord) -> dict[str, Any]:
        """Décomposition de la longueur aller : descentes et trajet sur racks."""
        na, nb = self._access_node(name_a, pos_a), self._access_node(name_b, pos_b)
        sp = self._shortest(na).get(nb)
        if sp is None:
            raise _err(
                f"RackGraph : aucun chemin entre {name_a!r} (nœud {na}) et {name_b!r} (nœud {nb}) "
                "— racks non connexes ou zone interdite sans contournement"
            )
        drop_a = _manhattan(pos_a, self.nodes[na])
        drop_b = _manhattan(pos_b, self.nodes[nb])
        return {"node_a": na, "node_b": nb, "drop_a_m": drop_a, "rack_m": sp, "drop_b_m": drop_b,
                "total_m": drop_a + sp + drop_b}

    def distance(self, name_a: str, pos_a: Coord, name_b: str, pos_b: Coord) -> float:
        return self.path_detail(name_a, pos_a, name_b, pos_b)["total_m"]


@dataclass(frozen=True)
class DistanceMatrix:
    """Distances ALLER relevées sur plan : ``{(a, b): d}`` [m], symétriques."""

    distances: Mapping[tuple[str, str], float]

    def __post_init__(self) -> None:
        clean: dict[tuple[str, str], float] = {}
        for (a, b), d in self.distances.items():
            d = float(d)
            if not math.isfinite(d) or d < 0:
                raise _err(f"DistanceMatrix : distance {a}-{b} invalide ({d!r})")
            clean[_pair_key(str(a), str(b))] = d
        object.__setattr__(self, "distances", clean)

    def distance(self, name_a: str, pos_a: Coord, name_b: str, pos_b: Coord) -> float:
        try:
            return self.distances[_pair_key(name_a, name_b)]
        except KeyError:
            raise _err(f"DistanceMatrix : distance {name_a}-{name_b} non renseignée") from None


@dataclass(frozen=True)
class DetourFactor:
    """Manhattan × facteur de détour : ``default`` pour toutes les paires, ``pairs`` pour
    les paires particulières (détour NON uniforme)."""

    default: float = 1.0
    pairs: Mapping[tuple[str, str], float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        clean = {_pair_key(str(a), str(b)): float(f) for (a, b), f in self.pairs.items()}
        for k, f in [(("*", "*"), float(self.default)), *clean.items()]:
            if not math.isfinite(f) or f < 1.0:
                raise _err(f"DetourFactor : facteur {k} doit être >= 1 (reçu {f!r})")
        object.__setattr__(self, "pairs", clean)

    def distance(self, name_a: str, pos_a: Coord, name_b: str, pos_b: Coord) -> float:
        f = self.pairs.get(_pair_key(name_a, name_b), self.default)
        return _manhattan(pos_a, pos_b) * f


@dataclass(frozen=True)
class ImposedPaths:
    """Chemins imposés pour certaines paires ; Manhattan (ou ``fallback``) pour les autres.

    Parameters
    ----------
    paths
        ``{(a, b): chemin}`` où ``chemin`` est soit une longueur ALLER [m] relevée, soit
        une suite de points ``[(x, y, z), ...]`` du tracé réel. Pour une suite de points,
        la longueur = descente Manhattan de ``a`` au premier point + segments droits
        entre points (longueur euclidienne de chaque tronçon) + descente Manhattan du
        dernier point à ``b``. La paire est non orientée ; ``(a, b)`` peut nommer le
        courant de procédé et l'utilité.
    fallback
        Modèle pour les paires non décrites (`DetourFactor`, `RackGraph`...) ; ``None`` =
        Manhattan 3D.
    """

    paths: Mapping[tuple[str, str], Any]
    fallback: Any = None

    def __post_init__(self) -> None:
        clean: dict[tuple[str, str], Any] = {}
        for (a, b), path in self.paths.items():
            a, b = str(a), str(b)
            if isinstance(path, (int, float)):
                d = float(path)
                if not math.isfinite(d) or d < 0:
                    raise _err(f"ImposedPaths : longueur {a}-{b} invalide ({path!r})")
                value: Any = d
            else:
                pts = [tuple(float(v) for v in p) for p in path]
                if not pts or any(len(p) != 3 for p in pts):
                    raise _err(f"ImposedPaths : chemin {a}-{b} : points (x, y, z) attendus")
                value = (a, pts)  # orientation de la saisie : premier point côté ``a``
            clean[_pair_key(a, b)] = value
        object.__setattr__(self, "paths", clean)

    def path_detail(self, name_a: str, pos_a: Coord, name_b: str, pos_b: Coord) -> dict[str, Any]:
        value = self.paths.get(_pair_key(name_a, name_b))
        if value is None:
            if self.fallback is None:
                return {"imposed": False, "total_m": _manhattan(pos_a, pos_b)}
            return {"imposed": False, "total_m": float(self.fallback.distance(name_a, pos_a, name_b, pos_b))}
        if isinstance(value, float):
            return {"imposed": True, "total_m": value}
        first, pts = value
        if first != name_a:
            pts = list(reversed(pts))
        run = sum(math.dist(p, q) for p, q in zip(pts, pts[1:]))
        drop_a, drop_b = _manhattan(pos_a, pts[0]), _manhattan(pts[-1], pos_b)
        return {"imposed": True, "drop_a_m": drop_a, "path_m": run, "drop_b_m": drop_b,
                "total_m": drop_a + run + drop_b}

    def distance(self, name_a: str, pos_a: Coord, name_b: str, pos_b: Coord) -> float:
        return self.path_detail(name_a, pos_a, name_b, pos_b)["total_m"]


@dataclass(frozen=True)
class UtilityHeader:
    """Utilités distribuées par un collecteur horizontal à la cote ``z`` [m] qui passe
    au-dessus de chaque piquage : la longueur d'un échangeur d'utilité est la seule
    montée ``|z_procédé − z|`` (Souza et al. 2016, Table 6 : « (x, y, 15) »). Les paires
    procédé-procédé suivent ``fallback`` (Manhattan par défaut)."""

    z: float
    utilities: tuple[str, ...]
    fallback: Any = None

    def distance(self, name_a: str, pos_a: Coord, name_b: str, pos_b: Coord) -> float:
        if name_a in self.utilities and name_b in self.utilities:
            raise _err(f"UtilityHeader : paire de deux utilités {name_a}-{name_b}")
        if name_a in self.utilities:
            return abs(pos_b[2] - self.z)
        if name_b in self.utilities:
            return abs(pos_a[2] - self.z)
        if self.fallback is None:
            return _manhattan(pos_a, pos_b)
        return float(self.fallback.distance(name_a, pos_a, name_b, pos_b))


# ---------------------------------------------------------------------------
# Bâtiments-obstacles : plus court chemin de Manhattan qui les contourne
# ---------------------------------------------------------------------------

_SIDES = ("N", "S", "E", "W")


@dataclass(frozen=True)
class Building:
    """Bâtiment rectangulaire, obstacle aux lignes (vue en plan, axes du site).

    ``x_min < x_max`` et ``y_min < y_max`` [m]. Une ligne ne traverse jamais l'intérieur
    d'un bâtiment ; elle peut longer ses façades (``Obstacles.clearance`` = recul).

    ``z_min`` / ``z_max`` [m] (ajout du 13/12/2026) : hauteur du bâtiment, donnés ensemble.
    Sans eux (défaut), le bâtiment occupe toute la hauteur : obstacle en plan, comme
    avant. Avec eux, c'est un pavé : une ligne peut passer AU-DESSUS (pont de tuyauterie
    sur un atelier bas) ou dessous (bâtiment sur pilotis, ``z_min > 0``), et un équipement
    situé à un étage (``z`` entre ``z_min`` et ``z_max``) est DANS le bâtiment ; plus bas ou
    plus haut, il est dehors. Le tracé devient alors un Manhattan 3D (montées et descentes
    comptées), voir `Obstacles`.
    """

    name: str
    x_min: float
    y_min: float
    x_max: float
    y_max: float
    z_min: float | None = None
    z_max: float | None = None

    def __post_init__(self) -> None:
        if (self.z_min is None) != (self.z_max is None):
            raise _err(f"Building {self.name!r} : z_min et z_max se donnent ensemble")
        if self.z_min is not None:
            z0, z1 = float(self.z_min), float(self.z_max)
            if not (math.isfinite(z0) and math.isfinite(z1)) or z0 >= z1:
                raise _err(f"Building {self.name!r} : hauteur invalide (z_min={self.z_min!r} "
                           f">= z_max={self.z_max!r})")
            object.__setattr__(self, "z_min", z0)
            object.__setattr__(self, "z_max", z1)
        vals = [float(v) for v in (self.x_min, self.y_min, self.x_max, self.y_max)]
        if not all(math.isfinite(v) for v in vals) or vals[0] >= vals[2] or vals[1] >= vals[3]:
            raise _err(f"Building {self.name!r} : rectangle invalide {vals!r} (x_min<x_max, y_min<y_max)")
        for k, v in zip(("x_min", "y_min", "x_max", "y_max"), vals):
            object.__setattr__(self, k, v)

    @property
    def has_height(self) -> bool:
        return self.z_min is not None

    def contains(self, x: float, y: float, margin: float = 0.0, z: float | None = None) -> bool:
        """Point STRICTEMENT intérieur au rectangle élargi de ``margin`` ; avec ``z`` et une
        hauteur, au pavé élargi, plancher compris (sans hauteur, infini en z)."""
        inside = (self.x_min - margin < x < self.x_max + margin
                  and self.y_min - margin < y < self.y_max + margin)
        if inside and z is not None and self.z_min is not None:
            # plancher FERMÉ (un atelier posé au sol ne laisse pas passer une ligne au ras
            # du sol sous lui), toit ouvert (une ligne peut courir sur la toiture)
            return self.z_min - margin <= z < self.z_max + margin
        return inside


@dataclass(frozen=True)
class Obstacles:
    """Tracé de Manhattan qui CONTOURNE des bâtiments (obstacles rectangulaires en plan).

    La longueur ALLER entre deux courants est le plus court chemin orthogonal (norme L1)
    qui ne traverse l'intérieur d'aucun bâtiment, plus ``|Δz|`` (le plan est traité en
    2D ; la hauteur ne contourne rien). Le plus court chemin est cherché sur la grille de
    Hanan des coins des bâtiments (élargis du recul) et des points d'extrémité, qui
    contient toujours un plus court chemin rectilinéaire parmi des obstacles
    rectangulaires ; Dijkstra sur cette grille, résultat exact.

    Un courant SITUÉ DANS un bâtiment (équipement intérieur à un atelier) rejoint
    l'extérieur par un piquage droit jusqu'à une façade de ce bâtiment, puis la ligne
    circule dehors. ``exits`` règle ce piquage :

    * ``"nearest"`` (défaut) : façade la plus proche de l'équipement ;
    * ``"any"`` : n'importe quelle façade (le solveur de chemin choisit la meilleure) ;
    * ``"free"`` : le bâtiment hôte n'est pas un obstacle pour ses propres lignes
      (traversée libre de son atelier) ;
    * un dictionnaire ``{courant: règle}`` pour régler courant par courant, la règle étant
      l'une des trois ci-dessus, une façade ``"N"``, ``"S"``, ``"E"``, ``"W"`` (axe y vers
      le nord, x vers l'est), ou un point de traversée de mur ``(x, y)`` ; les courants
      absents suivent ``default_exit``.

    Parameters
    ----------
    buildings
        Les bâtiments (`Building`).
    clearance
        Recul des lignes par rapport aux façades [m] (défaut 0 : la ligne longe le mur).
    exits, default_exit
        Règle de sortie des courants intérieurs (voir ci-dessus).

    Un courant hors de tout bâtiment part directement de sa position. Une paire sans
    chemin (site fermé par les bâtiments) lève `InvalidLayoutError`.

    Bâtiments à étages (13/12/2026) : dès qu'un bâtiment a une hauteur (``z_min``,
    ``z_max``), le plus court chemin est cherché sur la grille de Hanan en 3D (mêmes
    coins élargis du recul, plus les cotes des toits, des sous-faces et des extrémités),
    toujours par Dijkstra : une ligne peut monter sur un pont de tuyauterie au-dessus d'un
    atelier bas, et chaque montée ou descente est comptée dans ``total_m`` et ``dz_m``.
    Un bâtiment sans hauteur reste infini en z. Le piquage d'un équipement intérieur sort
    par une façade à la cote de l'équipement. Sans aucune hauteur : calcul en plan
    inchangé.

    Traversée d'un atelier par un rack EXISTANT : par défaut, une ligne ne traverse
    jamais un atelier (sortie par la façade la plus proche). Un rack intérieur se donne
    comme chemin imposé de la branche concernée, les autres paires restant contournées ::

        ImposedPaths({("H2", "C2"): [(x, y, z), ...]}, fallback=Obstacles(batiments))
    """

    buildings: Sequence[Building]
    clearance: float = 0.0
    exits: Any = "nearest"
    default_exit: str = "nearest"

    def __post_init__(self) -> None:
        blds = tuple(self.buildings)
        if not blds:
            raise _err("Obstacles : aucun bâtiment (utiliser routing=None pour Manhattan libre)")
        if any(not isinstance(b, Building) for b in blds):
            raise _err("Obstacles : buildings doit contenir des Building")
        names = [b.name for b in blds]
        if len(set(names)) != len(names):
            raise _err(f"Obstacles : noms de bâtiments en double {names!r}")
        c = float(self.clearance)
        if not math.isfinite(c) or c < 0:
            raise _err(f"Obstacles : clearance doit être >= 0 (reçu {self.clearance!r})")
        for a in blds:
            for b in blds:
                if a.name < b.name and (a.x_min < b.x_max and b.x_min < a.x_max
                                        and a.y_min < b.y_max and b.y_min < a.y_max) and not (
                        a.has_height and b.has_height  # pavés superposés sans se toucher
                        and (a.z_max <= b.z_min or b.z_max <= a.z_min)):
                    raise _err(f"Obstacles : bâtiments {a.name!r} et {b.name!r} se chevauchent")
        rules = self.exits if isinstance(self.exits, Mapping) else {}
        default = self.exits if isinstance(self.exits, str) else self.default_exit
        for rule in (default, *rules.values()):
            self._check_rule(rule)
        object.__setattr__(self, "buildings", blds)
        object.__setattr__(self, "clearance", c)
        object.__setattr__(self, "_rules", {str(k): v for k, v in rules.items()})
        object.__setattr__(self, "_default", default)
        object.__setattr__(self, "_cache", {})

    @staticmethod
    def _check_rule(rule: Any) -> None:
        if isinstance(rule, str):
            if rule not in ("nearest", "any", "free", *_SIDES):
                raise _err(f"Obstacles : règle de sortie inconnue {rule!r}")
            return
        try:
            pt = tuple(float(v) for v in rule)
        except TypeError:
            raise _err(f"Obstacles : règle de sortie illisible {rule!r}") from None
        if len(pt) != 2:
            raise _err(f"Obstacles : point de sortie (x, y) attendu, reçu {rule!r}")

    # -- géométrie ---------------------------------------------------------
    def host(self, pos: Sequence[float]) -> Building | None:
        """Bâtiment qui contient le point (intérieur strict), ou ``None``."""
        x, y = float(pos[0]), float(pos[1])
        for b in self.buildings:
            if b.contains(x, y):
                return b
        return None

    def _blocked(self, x: float, y: float, skip: Building | None, skip2: Building | None) -> bool:
        c = self.clearance
        return any(b.contains(x, y, c) for b in self.buildings if b is not skip and b is not skip2)

    def _exits(self, name: str, pos: Coord) -> tuple[Building | None, list[tuple[float, float, float]]]:
        """(bâtiment traversable, [(x, y, longueur du piquage)]) pour un courant."""
        x, y = pos[0], pos[1]
        b = self.host(pos)
        if b is None:
            return None, [(x, y, 0.0)]
        rule = self._rules.get(name, self._default)  # type: ignore[attr-defined]
        if rule == "free":
            return b, [(x, y, 0.0)]
        c = self.clearance
        faces = {"N": (x, b.y_max + c), "S": (x, b.y_min - c),
                 "E": (b.x_max + c, y), "W": (b.x_min - c, y)}
        if isinstance(rule, str):
            if rule == "nearest":
                side = min(_SIDES, key=lambda s: abs(faces[s][0] - x) + abs(faces[s][1] - y))
                cand = [faces[side]]
            elif rule == "any":
                cand = [faces[s] for s in _SIDES]
            else:
                cand = [faces[rule]]
        else:
            cand = [tuple(float(v) for v in rule)]
        out = [(ex, ey, abs(ex - x) + abs(ey - y)) for ex, ey in cand
               if not self._blocked(ex, ey, None, None)]
        if not out:
            raise _err(f"Obstacles : aucune sortie possible pour {name!r} (façade bloquée par un "
                       "bâtiment voisin, réduire clearance ou imposer exits)")
        return None, out

    def path_detail(self, name_a: str, pos_a: Coord, name_b: str, pos_b: Coord) -> dict[str, Any]:
        """Tracé de la ligne ALLER : longueur, piquages, extérieur et polyligne en plan.

        Clés : ``total_m``, ``manhattan_m`` (L1 libre), ``detour_m`` (écart), ``stub_a_m``,
        ``stub_b_m`` (piquages intérieurs), ``outdoor_m``, ``dz_m``, ``polyline``
        (liste de points ``(x, y)`` de ``a`` vers ``b``).
        """
        key = (name_a, tuple(pos_a), name_b, tuple(pos_b))
        cache = self._cache  # type: ignore[attr-defined]
        if key in cache:
            return dict(cache[key])
        if any(b.has_height for b in self.buildings):
            out = self._path_3d(name_a, pos_a, name_b, pos_b)
            cache[key] = out
            return dict(out)
        free_a, ex_a = self._exits(name_a, pos_a)
        free_b, ex_b = self._exits(name_b, pos_b)
        c = self.clearance
        xs = {pos_a[0], pos_b[0], *(e[0] for e in ex_a + ex_b)}
        ys = {pos_a[1], pos_b[1], *(e[1] for e in ex_a + ex_b)}
        for b in self.buildings:
            xs.update((b.x_min - c, b.x_max + c))
            ys.update((b.y_min - c, b.y_max + c))
        xs_l, ys_l = sorted(xs), sorted(ys)

        def ok_pt(x: float, y: float) -> bool:
            return not self._blocked(x, y, free_a, free_b)

        eps = 1e-7 * (1.0 + max(abs(v) for v in (*xs_l, *ys_l)))

        def ok_edge(x0: float, y0: float, x1: float, y1: float) -> bool:
            # milieu hors des bâtiments, et au moins un côté libre : une façade se longe,
            # mais la jointure de deux bâtiments accolés ne se franchit pas
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            if not ok_pt(mx, my):
                return False
            if y0 == y1:
                return ok_pt(mx, my + eps) or ok_pt(mx, my - eps)
            return ok_pt(mx + eps, my) or ok_pt(mx - eps, my)

        # Dijkstra lexicographique (longueur, nombre de coudes) : à longueur égale, le
        # tracé le moins coudé est retenu (états = nœud × direction d'arrivée).
        start, goal = ("A",), ("B",)
        targets = {(ex, ey): stub for ex, ey, stub in ex_b}
        xi = {v: k for k, v in enumerate(xs_l)}
        yi = {v: k for k, v in enumerate(ys_l)}
        best: dict[Any, tuple[float, int]] = {start: (0.0, 0)}
        prev: dict[Any, Any] = {}
        heap: list[tuple[float, int, int, Any]] = [(0.0, 0, 0, start)]
        tick, found = 1, None
        while heap:
            d, nb, _, u = heapq.heappop(heap)
            if (d, nb) > best.get(u, (math.inf, 0)):
                continue
            if u == goal:
                found = u
                break
            if u == start:
                nbrs = [(((ex, ey), None), stub, 0) for ex, ey, stub in ex_a]
            else:
                (ux, uy), udir = u
                i, j = xi[ux], yi[uy]
                nbrs = []
                for dirn, (di, dj) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
                    ii, jj = i + di, j + dj
                    if 0 <= ii < len(xs_l) and 0 <= jj < len(ys_l):
                        vx, vy = xs_l[ii], ys_l[jj]
                        if ok_pt(vx, vy) and ok_edge(ux, uy, vx, vy):
                            bend = 0 if udir in (None, dirn) else 1
                            nbrs.append((((vx, vy), dirn), abs(vx - ux) + abs(vy - uy), bend))
                if (ux, uy) in targets:
                    nbrs.append((goal, targets[(ux, uy)], 0))
            for v, w, bend in nbrs:
                cand = (d + w, nb + bend)
                if cand[0] < best.get(v, (math.inf, 0))[0] - 1e-9 or (
                        abs(cand[0] - best.get(v, (math.inf, 0))[0]) <= 1e-9 and cand[1] < best[v][1]):
                    best[v], prev[v] = cand, u
                    heapq.heappush(heap, (cand[0], cand[1], tick, v))
                    tick += 1
        if found is None:
            raise _err(f"Obstacles : aucun chemin entre {name_a!r} et {name_b!r} "
                       "(site fermé par les bâtiments)")
        nodes = [goal]
        while nodes[-1] != start:
            nodes.append(prev[nodes[-1]])
        inner = [n[0] for n in reversed(nodes) if n not in (start, goal)]
        dist = {goal: best[goal][0]}
        stub_a = next(s for ex, ey, s in ex_a if (ex, ey) == inner[0])
        stub_b = targets[inner[-1]]
        pts = [(float(pos_a[0]), float(pos_a[1])), *inner, (float(pos_b[0]), float(pos_b[1]))]
        poly: list[tuple[float, float]] = []
        for p in pts:  # fusion des points confondus et alignés
            if poly and p == poly[-1]:
                continue
            if len(poly) >= 2 and ((poly[-2][0] == poly[-1][0] == p[0])
                                   or (poly[-2][1] == poly[-1][1] == p[1])):
                poly[-1] = p
            else:
                poly.append(p)
        dz = abs(float(pos_a[2]) - float(pos_b[2]))
        plan = dist[goal]
        l1 = abs(pos_a[0] - pos_b[0]) + abs(pos_a[1] - pos_b[1]) + dz
        out = {"total_m": plan + dz, "manhattan_m": l1, "detour_m": plan + dz - l1,
               "stub_a_m": stub_a, "stub_b_m": stub_b, "outdoor_m": plan - stub_a - stub_b,
               "dz_m": dz, "polyline": poly}
        cache[key] = out
        return dict(out)

    def distance(self, name_a: str, pos_a: Coord, name_b: str, pos_b: Coord) -> float:
        return self.path_detail(name_a, pos_a, name_b, pos_b)["total_m"]

    # -- 3D (bâtiments à étages) ---------------------------------------------
    def _host3(self, pos: Sequence[float]) -> Building | None:
        x, y, z = float(pos[0]), float(pos[1]), float(pos[2])
        for b in self.buildings:
            if b.contains(x, y, z=z):
                return b
        return None

    def _blocked3(self, x: float, y: float, z: float, skip: Any, skip2: Any) -> bool:
        c = self.clearance
        return any(b.contains(x, y, c, z=z) for b in self.buildings
                   if b is not skip and b is not skip2)

    def _exits3(self, name: str, pos: Coord) -> tuple[Building | None, list[tuple]]:
        """Comme `_exits`, à la cote de l'équipement : [(x, y, z, piquage)]."""
        x, y, z = float(pos[0]), float(pos[1]), float(pos[2])
        b = self._host3(pos)
        if b is None:
            return None, [(x, y, z, 0.0)]
        rule = self._rules.get(name, self._default)  # type: ignore[attr-defined]
        if rule == "free":
            return b, [(x, y, z, 0.0)]
        c = self.clearance
        faces = {"N": (x, b.y_max + c), "S": (x, b.y_min - c),
                 "E": (b.x_max + c, y), "W": (b.x_min - c, y)}
        if isinstance(rule, str):
            if rule == "nearest":
                side = min(_SIDES, key=lambda s: abs(faces[s][0] - x) + abs(faces[s][1] - y))
                cand = [faces[side]]
            elif rule == "any":
                cand = [faces[s] for s in _SIDES]
            else:
                cand = [faces[rule]]
        else:
            cand = [tuple(float(v) for v in rule)]
        out = [(ex, ey, z, abs(ex - x) + abs(ey - y)) for ex, ey in cand
               if not self._blocked3(ex, ey, z, None, None)]
        if not out:
            raise _err(f"Obstacles : aucune sortie possible pour {name!r} (façade bloquée par un "
                       "bâtiment voisin, réduire clearance ou imposer exits)")
        return None, out

    def _path_3d(self, name_a: str, pos_a: Coord, name_b: str, pos_b: Coord) -> dict[str, Any]:
        """Plus court chemin rectilinéaire 3D parmi des pavés (grille de Hanan 3D, Dijkstra
        lexicographique longueur puis coudes, comme en plan)."""
        free_a, ex_a = self._exits3(name_a, pos_a)
        free_b, ex_b = self._exits3(name_b, pos_b)
        c = self.clearance
        xs = {float(pos_a[0]), float(pos_b[0]), *(e[0] for e in ex_a + ex_b)}
        ys = {float(pos_a[1]), float(pos_b[1]), *(e[1] for e in ex_a + ex_b)}
        zs = {float(pos_a[2]), float(pos_b[2])}
        for b in self.buildings:
            xs.update((b.x_min - c, b.x_max + c))
            ys.update((b.y_min - c, b.y_max + c))
            if b.has_height:
                zs.update((b.z_min - c, b.z_max + c))
        axes = [sorted(xs), sorted(ys), sorted(zs)]
        idx = [{v: k for k, v in enumerate(a)} for a in axes]
        eps = 1e-7 * (1.0 + max(abs(v) for a in axes for v in a))

        def ok(p: tuple) -> bool:
            return not self._blocked3(p[0], p[1], p[2], free_a, free_b)

        def ok_edge(p: tuple, q: tuple, ax: int) -> bool:
            m = tuple((p[k] + q[k]) / 2 for k in range(3))
            if not ok(m):
                return False
            for k in range(3):  # une face se longe, une jointure de pavés accolés non
                if k == ax:
                    continue
                for sgn in (eps, -eps):
                    mm = list(m)
                    mm[k] += sgn
                    if ok(tuple(mm)):
                        return True
            return False

        start, goal = ("A",), ("B",)
        targets = {(ex, ey, ez): stub for ex, ey, ez, stub in ex_b}
        best: dict[Any, tuple[float, int]] = {start: (0.0, 0)}
        prev: dict[Any, Any] = {}
        heap: list[tuple[float, int, int, Any]] = [(0.0, 0, 0, start)]
        tick, found = 1, None
        steps = [(ax, sgn) for ax in range(3) for sgn in (1, -1)]
        while heap:
            d, nb, _, u = heapq.heappop(heap)
            if (d, nb) > best.get(u, (math.inf, 0)):
                continue
            if u == goal:
                found = u
                break
            if u == start:
                nbrs = [(((ex, ey, ez), None), stub, 0) for ex, ey, ez, stub in ex_a]
            else:
                p, udir = u
                ii = [idx[k][p[k]] for k in range(3)]
                nbrs = []
                for dirn, (ax, sgn) in enumerate(steps):
                    j = ii[ax] + sgn
                    if 0 <= j < len(axes[ax]):
                        q = list(p)
                        q[ax] = axes[ax][j]
                        q = tuple(q)
                        if ok(q) and ok_edge(p, q, ax):
                            bend = 0 if udir in (None, dirn) else 1
                            nbrs.append(((q, dirn), abs(q[ax] - p[ax]), bend))
                if p in targets:
                    nbrs.append((goal, targets[p], 0))
            for v, w, bend in nbrs:
                cand = (d + w, nb + bend)
                old = best.get(v, (math.inf, 0))
                if cand[0] < old[0] - 1e-9 or (abs(cand[0] - old[0]) <= 1e-9 and cand[1] < old[1]):
                    best[v], prev[v] = cand, u
                    heapq.heappush(heap, (cand[0], cand[1], tick, v))
                    tick += 1
        if found is None:
            raise _err(f"Obstacles : aucun chemin entre {name_a!r} et {name_b!r} "
                       "(site fermé par les bâtiments)")
        nodes = [goal]
        while nodes[-1] != start:
            nodes.append(prev[nodes[-1]])
        inner = [n[0] for n in reversed(nodes) if n not in (start, goal)]
        stub_a = next(s for ex, ey, ez, s in ex_a if (ex, ey, ez) == inner[0])
        stub_b = targets[inner[-1]]
        pts = [tuple(float(v) for v in pos_a[:3]), *inner, tuple(float(v) for v in pos_b[:3])]
        poly3: list[tuple[float, float, float]] = []
        for q in pts:  # fusion des points confondus et alignés
            if poly3 and q == poly3[-1]:
                continue
            if len(poly3) >= 2 and sum(poly3[-2][k] == poly3[-1][k] == q[k] for k in range(3)) == 2:
                poly3[-1] = q
            else:
                poly3.append(q)
        total = best[goal][0]
        dz = sum(abs(b[2] - a[2]) for a, b in zip(poly3, poly3[1:]))
        l1 = sum(abs(float(pos_a[k]) - float(pos_b[k])) for k in range(3))
        poly: list[tuple[float, float]] = []
        for q in poly3:
            if not poly or (q[0], q[1]) != poly[-1]:
                poly.append((q[0], q[1]))
        return {"total_m": total, "manhattan_m": l1, "detour_m": total - l1,
                "stub_a_m": stub_a, "stub_b_m": stub_b, "outdoor_m": total - stub_a - stub_b,
                "dz_m": dz, "polyline": poly, "polyline_3d": poly3}

    def plot(self, positions: Mapping[str, Sequence[float]], pairs: Iterable[tuple[str, str]] = (),
             ax: Any = None, colors: Mapping[str, str] | None = None) -> Any:
        """Plan du site (matplotlib) : bâtiments, courants et tracés des ``pairs``."""
        import matplotlib.pyplot as plt
        from matplotlib.patches import Rectangle

        if ax is None:
            _, ax = plt.subplots(figsize=(7, 7))
        for b in self.buildings:
            ax.add_patch(Rectangle((b.x_min, b.y_min), b.x_max - b.x_min, b.y_max - b.y_min,
                                   facecolor="#156082", edgecolor="#042433", alpha=0.85))
            ax.text((b.x_min + b.x_max) / 2, (b.y_min + b.y_max) / 2, b.name, color="w",
                    ha="center", va="center")
        for a, b in pairs:
            pa, pb = tuple(positions[a]), tuple(positions[b])
            poly = self.path_detail(a, (*pa[:2], *(pa[2:] or (0.0,))), b,
                                    (*pb[:2], *(pb[2:] or (0.0,))))["polyline"]
            col = (colors or {}).get(f"{a}-{b}", "#C00000")
            ax.plot([p[0] for p in poly], [p[1] for p in poly], color=col, lw=2)
        for n, p in positions.items():
            ax.plot(p[0], p[1], "o", ms=9, color="#E97132" if n.startswith("H") else "#0F9ED5",
                    mec="k")
            ax.annotate(n, (p[0], p[1]), xytext=(4, 4), textcoords="offset points")
        ax.set_aspect("equal")
        ax.set_xlabel("x [m]")
        ax.set_ylabel("y [m]")
        return ax


__all__ = ["UtilityHeader", "ImposedPaths", "RackGraph", "DistanceMatrix", "DetourFactor",
           "Building", "Obstacles"]
