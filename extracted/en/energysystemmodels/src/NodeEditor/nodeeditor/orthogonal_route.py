# -*- coding: utf-8 -*-
"""Tracé des liaisons à angles droits (demande de Zoheir du 23/12/2026).

Sans bibliothèque graphique : des points et des rectangles (x, y, largeur, hauteur).

* `simple_route` : tracé immédiat, recalculé à chaque déplacement. La liaison SORT du symbole
  par le côté où se trouve sa prise et ENTRE dans l'autre par le côté de la sienne ; elle ne
  traverse aucun des deux symboles. L'ancien coude unique (horizontale puis verticale)
  ignorait ce côté : le retour d'un cycle fermé passait par-dessus les équipements.
* `find_route` : tracé posé par « Arranger » et dans les exemples livrés ; il contourne en
  plus les AUTRES symboles et ne se superpose pas aux liaisons déjà tracées.

Longueurs en pixels de scène ; les pénalités sont des choix d'affichage, pas des données.
La version web (EnergySystemModels GUI) reprend `simple_route` à l'identique dans `schema.js`.
"""
import heapq
import math

STUB = 16.0             #: longueur droite minimale devant une prise
BEND_COST = 30.0        #: coût d'un coude
HIT_COST = 2000.0       #: coût d'un symbole traversé ou d'un demi-tour
CROSS_COST = 60.0       #: coût d'un croisement avec une liaison déjà tracée
LANE = 10.0             #: écart entre deux liaisons parallèles


def outward(point, rect, is_output):
    """Direction de sortie d'une prise : le côté du symbole dont elle est la plus proche.
    Prise au centre du symbole : une sortie part à droite, une entrée arrive par la gauche."""
    x, y, w, h = rect
    gauche, droite = point[0] - x, x + w - point[0]
    haut, bas = point[1] - y, y + h - point[1]
    if is_output:
        cotes = ((droite, (1, 0)), (bas, (0, 1)), (haut, (0, -1)), (gauche, (-1, 0)))
    else:
        cotes = ((gauche, (-1, 0)), (haut, (0, -1)), (bas, (0, 1)), (droite, (1, 0)))
    meilleur = cotes[0]
    for c in cotes[1:]:
        if c[0] < meilleur[0] - 0.5:
            meilleur = c
    return meilleur[1]


def simplify(points):
    """Retire les points confondus et ceux d'un même alignement."""
    sortie = []
    for p in points:
        if sortie and abs(p[0] - sortie[-1][0]) < 1e-6 and abs(p[1] - sortie[-1][1]) < 1e-6:
            continue
        if len(sortie) >= 2:
            a, b = sortie[-2], sortie[-1]
            ab, bp = (b[0] - a[0], b[1] - a[1]), (p[0] - b[0], p[1] - b[1])
            if abs(ab[0] * bp[1] - ab[1] * bp[0]) < 1e-6 and ab[0] * bp[0] + ab[1] * bp[1] > 0:
                sortie[-1] = p
                continue
        sortie.append(p)
    return sortie


def crosses(a, b, rect, inset=1.0):
    """Le segment horizontal ou vertical a-b passe-t-il à l'intérieur du rectangle ?"""
    x, y, w, h = rect
    return (min(a[0], b[0]) < x + w - inset and max(a[0], b[0]) > x + inset
            and min(a[1], b[1]) < y + h - inset and max(a[1], b[1]) > y + inset)


def route_cost(points, rects):
    total = 0.0
    for i in range(len(points) - 1):
        a, b = points[i], points[i + 1]
        total += abs(a[0] - b[0]) + abs(a[1] - b[1])
        if i:
            z = points[i - 1]
            total += BEND_COST
            if (a[0] - z[0]) * (b[0] - a[0]) + (a[1] - z[1]) * (b[1] - a[1]) < 0:
                total += HIT_COST                       # demi-tour
    for k, r in enumerate(rects):
        # la prise de départ (ou d'arrivée) est sur SON symbole : ce segment ne compte pas
        debut, fin = (1 if k == 0 else 0), len(points) - (2 if k == 1 else 1)
        for i in range(debut, fin):
            if crosses(points[i], points[i + 1], r):
                total += HIT_COST
    return total


def _amorce(p, u, q, v):
    """Longueur droite devant les prises : réduite entre deux prises proches qui se font face."""
    if u[0] == -v[0] and u[1] == -v[1]:
        face = (q[0] - p[0]) * u[0] + (q[1] - p[1]) * u[1]
        if 0 < face < 2 * STUB:
            return face / 2.0
    return STUB


def simple_route(p, u, q, v, ra, rb):
    """Points du tracé de la prise `p` (direction de sortie `u`, symbole `ra`) à la prise `q`
    (direction de sortie `v`, symbole `rb`). Le moins coûteux de quelques tracés à quatre
    coudes au plus : longueur, coudes, puis symboles traversés et demi-tours."""
    if (u[0] == -v[0] and u[1] == -v[1] and abs((q[0] - p[0]) * u[1]) < 0.75
            and abs((q[1] - p[1]) * u[0]) < 0.75
            and (q[0] - p[0]) * u[0] + (q[1] - p[1]) * u[1] > 0):
        return [p, q]
    m = _amorce(p, u, q, v)
    a, b = (p[0] + u[0] * m, p[1] + u[1] * m), (q[0] + v[0] * m, q[1] + v[1] * m)
    xs, ys = [(a[0] + b[0]) / 2.0], [(a[1] + b[1]) / 2.0]
    for x, y, w, h in (ra, rb):
        xs += [x - STUB, x + w + STUB]
        ys += [y - STUB, y + h + STUB]
    # à coût égal, le premier l'emporte : le palier au milieu, puis les coudes uniques
    essais = [[(xs[0], a[1]), (xs[0], b[1])], [(b[0], a[1])], [(a[0], b[1])]]
    essais += [[(x, a[1]), (x, b[1])] for x in xs] + [[(a[0], y), (b[0], y)] for y in ys]
    meilleur, cout = None, math.inf
    for milieu in essais:
        points = simplify([p, a] + milieu + [b, q])
        c = route_cost(points, (ra, rb))
        if c < cout - 1e-6:
            meilleur, cout = points, c
    return meilleur


def shifted_route(route, p, q, tolerance=1.0):
    """Tracé enregistré, si les deux prises n'ont pas bougé l'une par rapport à l'autre
    (déplacer tout le schéma déplace le tracé) ; sinon None."""
    try:
        (x0, y0), (x1, y1) = route[0], route[-1]
    except (TypeError, ValueError, IndexError):
        return None
    dx, dy = p[0] - x0, p[1] - y0
    if abs(q[0] - x1 - dx) > tolerance or abs(q[1] - y1 - dy) > tolerance:
        return None
    return [p] + [(x + dx, y + dy) for x, y in route[1:-1]] + [q]


def leaves_well(points, u, v):
    """Le tracé part-il dans la direction `u`, et arrive-t-il à l'opposé de `v` ?"""
    (ax, ay), (bx, by), (cx, cy), (dx, dy) = points[0], points[1], points[-2], points[-1]
    return ((bx - ax) * u[0] + (by - ay) * u[1] > 0.0
            and (cx - dx) * v[0] + (cy - dy) * v[1] > 0.0)


def hits(points, rects, own=()):
    """Nombre de rectangles traversés (`own` : ceux des deux symboles reliés, à part)."""
    n = 0
    for r in rects:
        n += any(crosses(points[i], points[i + 1], r) for i in range(len(points) - 1))
    for k, r in enumerate(own):
        debut, fin = (1 if k == 0 else 0), len(points) - (2 if k == 1 else 1)
        n += any(crosses(points[i], points[i + 1], r) for i in range(debut, fin))
    return n


def find_route(p, u, q, v, ra, rb, others=(), laid=(), margin=14.0):
    """Tracé le moins coûteux (A* sur une grille tirée des symboles) qui contourne `others`.

    `laid` : segments ((x1, y1), (x2, y2)) déjà tracés ; se superposer à l'un d'eux est exclu,
    le croiser est pénalisé. Rend None s'il n'existe aucun passage."""
    m = _amorce(p, u, q, v)
    a, b = (p[0] + u[0] * m, p[1] + u[1] * m), (q[0] + v[0] * m, q[1] + v[1] * m)
    rects = [ra, rb] + list(others)
    xs, ys = {a[0], b[0], (a[0] + b[0]) / 2.0}, {a[1], b[1], (a[1] + b[1]) / 2.0}
    for x, y, w, h in rects:
        xs.update((x - margin, x + w + margin))
        ys.update((y - margin, y + h + margin))
    for s, e in laid:
        if s[0] == e[0]:
            xs.update((s[0] - LANE, s[0] + LANE))
        if s[1] == e[1]:
            ys.update((s[1] - LANE, s[1] + LANE))
    xs, ys = sorted(xs), sorted(ys)
    ix, iy = {x: i for i, x in enumerate(xs)}, {y: i for i, y in enumerate(ys)}
    # Pour chaque ligne de la grille, seulement ce qui peut la gêner : les symboles qu'elle
    # traverse, les liaisons qu'elle longerait, celles qu'elle peut croiser (k = 1 : ligne
    # horizontale ; k = 0 : verticale ; la position le long de la ligne est l'indice 1 - k).
    lignes = {}

    def ligne(k, valeur):
        cle = (k, valeur)
        if cle not in lignes:
            j = 1 - k
            lignes[cle] = (
                [(r[j] + 1.0, r[j] + r[j + 2] - 1.0) for r in rects
                 if r[k] + 1.0 < valeur < r[k] + r[k + 2] - 1.0],
                [(min(s[j], e[j]), max(s[j], e[j])) for s, e in laid
                 if s[k] == e[k] and abs(s[k] - valeur) < LANE * 0.6],
                [s[j] for s, e in laid
                 if s[j] == e[j] and min(s[k], e[k]) < valeur < max(s[k], e[k])])
        return lignes[cle]

    cache = {}

    def pas(i, j, di, dj):
        """Coût du pas de grille, None s'il est interdit."""
        cle = (i, j, di, dj) if di + dj > 0 else (i + di, j + dj, -di, -dj)
        if cle in cache:
            return cache[cle]
        i, j, di, dj = cle
        if di:
            debut, fin_, (murs, longs, travers) = xs[i], xs[i + 1], ligne(1, ys[j])
        else:
            debut, fin_, (murs, longs, travers) = ys[j], ys[j + 1], ligne(0, xs[i])
        cout = fin_ - debut
        for x0, x1 in murs:
            if x0 < fin_ and x1 > debut:
                cout = None
                break
        else:
            for x0, x1 in longs:
                if x0 < fin_ - 0.5 and x1 > debut + 0.5:
                    cout = None
                    break
            else:
                for x in travers:
                    if debut < x <= fin_:
                        cout += CROSS_COST
        cache[cle] = cout
        return cout

    depart, but = (ix[a[0]], iy[a[1]], u), (ix[b[0]], iy[b[1]])
    fin = (-v[0], -v[1])
    file_, vus, amont = [(0.0, 0, depart)], {depart: 0.0}, {}
    numero = 0
    while file_:
        _, _, etat = heapq.heappop(file_)
        i, j, d = etat
        ici = vus[etat]
        if (i, j) == but and d == fin:
            chemin = []
            while etat is not None:
                chemin.append((xs[etat[0]], ys[etat[1]]))
                etat = amont.get(etat)
            return simplify([p] + chemin[::-1] + [q])
        for e in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if e == (-d[0], -d[1]):
                continue
            if (i, j) == but and e == fin:
                suivant, cout = (i, j, e), BEND_COST       # tourner sur place vers la prise
            else:
                if not (0 <= i + e[0] < len(xs) and 0 <= j + e[1] < len(ys)):
                    continue
                c = pas(i, j, e[0], e[1])
                if c is None:
                    continue
                suivant, cout = (i + e[0], j + e[1], e), c + (BEND_COST if e != d else 0.0)
            total = ici + cout
            if total < vus.get(suivant, math.inf) - 1e-9:
                vus[suivant], amont[suivant] = total, etat
                numero += 1
                reste = abs(xs[suivant[0]] - b[0]) + abs(ys[suivant[1]] - b[1])
                heapq.heappush(file_, (total + reste, numero, suivant))
    return None
