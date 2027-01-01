# -*- coding: utf-8 -*-
"""Formes fermées, lignes et flèches d'un schéma, sur l'image (OpenCV).

* FORME : zone de fond entièrement entourée d'un trait (boîte, cercle, symbole) ;
* RÉSEAU : traits reliés entre eux, une fois les textes et les formes retirés. Un
  croisement à quatre branches SANS point de jonction laisse passer chaque ligne tout
  droit ; un té, ou un point, les relie ;
* BORNE : extrémité d'un réseau, sur une forme ou libre ; son sens vient de la flèche
  la plus proche le long du réseau.

Les traits interrompus (lignes de signal, d'instrumentation) ne sont pas suivis.
Aucune sémantique ici : les noms viennent de ``lecture_locale``.
"""
from collections import deque
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import numpy as np

from PyqtSimulator.schema_import.modele import LectureImpossible

try:
    import cv2
except ImportError:                                  # dépendance facultative : voir analyser()
    cv2 = None

#: Au-delà de cette part de l'image, une zone fermée est du fond (cadre, intérieur d'un circuit).
PART_FOND = 0.15


@dataclass
class Forme:
    boite: Tuple[float, float, float, float]
    masque_id: int


@dataclass
class Borne:
    point: Tuple[float, float]
    forme: Optional[int] = None                      # indice de forme ; None = extrémité libre
    sens: Optional[str] = None                       # « depart » (fluide qui sort de la forme) / « arrivee »


@dataclass
class Reseau:
    bornes: List[Borne] = field(default_factory=list)
    centre: Tuple[float, float] = (0.0, 0.0)


@dataclass
class Traces:
    formes: List[Forme]
    reseaux: List[Reseau]
    epaisseur: float
    encre: Optional[np.ndarray] = None


def _verifier_cv2():
    if cv2 is None:
        from PyqtSimulator.schema_import.lecture import INSTALLER
        raise LectureImpossible("Bibliothèque absente (opencv-python). Installer : %s" % INSTALLER)


def _disque(rayon):
    r = max(1, int(round(rayon)))
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


# ---------------------------------------------------------------------------
def _encre(image):
    """Traits (toutes couleurs) et contours des aplats, en booléen."""
    if np.median(image) < 110:                       # dessin clair sur fond sombre
        image = 255 - image
    k = max(15, max(image.shape[:2]) // 90) | 1
    fond = cv2.morphologyEx(image, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
    traits = (fond.astype(np.int16) - image).max(axis=2) > 45
    page = np.median(image.reshape(-1, 3), axis=0)
    aplats = (np.abs(fond.astype(np.int16) - page).max(axis=2) > 22).astype(np.uint8)
    aplats = cv2.morphologyEx(aplats, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    contour = cv2.morphologyEx(aplats, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
    encre = (traits | contour).astype(np.uint8)
    return cv2.morphologyEx(encre, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))


def _retirer_textes(encre, textes):
    """Efface les traits entièrement contenus dans une boîte de texte (les lettres) ; une
    ligne qui traverse le texte est conservée."""
    n, lab, stats, _ = cv2.connectedComponentsWithStats(encre, connectivity=8)
    x0, y0 = stats[:, 0], stats[:, 1]
    x1, y1 = x0 + stats[:, 2], y0 + stats[:, 3]
    efface = np.zeros(n, bool)
    for t in textes:
        m = max(3.0, 0.25 * t.hauteur)
        a, b, c, d = t.boite
        efface |= (x0 >= a - m) & (y0 >= b - m) & (x1 <= c + m) & (y1 <= d + m)
    efface[0] = False
    encre = encre.copy()
    encre[efface[lab]] = 0
    return encre


def _epaisseur(encre):
    """Épaisseur médiane des traits, prise sur leur axe : les aplats (pastilles, flèches
    pleines) y comptent peu, alors qu'ils dominent en surface."""
    d = cv2.distanceTransform(encre, cv2.DIST_L2, 5)
    v = d[(encre > 0) & (d >= cv2.dilate(d, np.ones((3, 3), np.uint8)) - 0.01)]
    return float(np.clip(2.0 * np.median(v) - 1.0, 2.0, 15.0)) if v.size else 2.0


def _boucher(encre, aire_max):
    """Remplit les trous minuscules (pointes de flèche évidées, défauts de tracé)."""
    n, lab, stats, _ = cv2.connectedComponentsWithStats(1 - encre, connectivity=4)
    petits = stats[:, 4] < aire_max
    petits[0] = False
    encre = encre.copy()
    encre[petits[lab]] = 1
    return encre


# ---------------------------------------------------------------------------
def _formes(encre, ep, textes, est_nom, part_fond=PART_FOND, part_petite=0.004):
    """Zones fermées regroupées en formes : (masque étiqueté 0..n, [Forme]).

    Un symbole à plusieurs cases (pompe, échangeur) est recomposé. L'intérieur d'une boucle
    de tuyauterie n'est pas une forme : il borde plusieurs formes déjà nommées."""
    h, w = encre.shape
    n, lab, stats, _ = cv2.connectedComponentsWithStats(1 - encre, connectivity=4)
    bord = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])))
    trous = [i for i in range(1, n) if i not in bord and stats[i, 4] < part_fond * h * w]
    if not trous:
        return np.zeros((h, w), np.int32), []
    nommes = {}
    for t in textes:
        x, y = t.centre
        xi, yi = int(np.clip(x, 0, w - 1)), int(np.clip(y, 0, h - 1))
        i = int(lab[yi, xi])
        if i in trous or i == 0:
            if i == 0:                               # centre du texte posé sur un trait
                f = lab[max(0, yi - 6):yi + 7, max(0, xi - 6):xi + 7]
                c = [j for j in np.unique(f) if j in trous]
                if not c:
                    continue
                i = int(c[0])
            if est_nom(t.texte):
                nommes.setdefault(i, 0)
                nommes[i] += 1
    # voisinage : deux zones séparées par un seul trait
    r = int(np.ceil(1.5 * ep)) + 2                   # deux formes distinctes sont à 2 traits au moins
    noyau = np.ones((2 * r + 1, 2 * r + 1), np.uint8)
    ensemble = set(trous)
    voisins = {i: set() for i in trous}
    for i in trous:
        x, y, l, H, _ = stats[i]
        ya, yb, xa, xb = max(0, y - r), min(h, y + H + r), max(0, x - r), min(w, x + l + r)
        vue = lab[ya:yb, xa:xb]
        autour = np.unique(vue[cv2.dilate((vue == i).astype(np.uint8), noyau) > 0])
        voisins[i] = {int(j) for j in autour if int(j) in ensemble and j != i}
    boucles = {i for i in trous if i not in nommes and len(voisins[i] & set(nommes)) >= 2}
    aire_petite = part_petite * max(h, w) ** 2       # rapportée au grand côté, fixe à la lecture
    parent = {i: i for i in trous if i not in boucles}

    def racine(i):
        while parent[i] != i:
            i = parent[i]
        return i

    def solidite(groupe):
        x0, y0 = min(stats[i, 0] for i in groupe), min(stats[i, 1] for i in groupe)
        x1 = max(stats[i, 0] + stats[i, 2] for i in groupe)
        y1 = max(stats[i, 1] + stats[i, 3] for i in groupe)
        m = np.isin(lab[y0:y1, x0:x1], list(groupe)).astype(np.uint8)
        m = cv2.morphologyEx(cv2.copyMakeBorder(m, r, r, r, r, cv2.BORDER_CONSTANT), cv2.MORPH_CLOSE, noyau)
        # trous comblés : une pastille posée au milieu d'un symbole ne le creuse pas
        contours, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(m, contours, -1, 1, cv2.FILLED)
        enveloppe = cv2.contourArea(cv2.convexHull(cv2.findNonZero(m)))
        return m.sum() / enveloppe if enveloppe else 1.0

    groupes = {i: {i} for i in parent}
    for i in sorted(parent, key=lambda j: stats[j, 4]):
        for j in sorted(voisins[i]):
            if j not in parent:
                continue
            a, b = racine(i), racine(j)
            if a == b:
                continue
            union = groupes[a] | groupes[b]
            if len(union & set(nommes)) > 1:
                continue
            petites = all(stats[q, 4] < aire_petite for q in (i, j))
            if petites or solidite(union) > 0.92:
                parent[b] = a
                groupes[a] = union
    etiq = np.zeros((h, w), np.int32)
    formes = []
    for g in parent:
        if racine(g) != g:
            continue
        groupe = groupes[g]
        x0, y0 = min(stats[i, 0] for i in groupe), min(stats[i, 1] for i in groupe)
        x1 = max(stats[i, 0] + stats[i, 2] for i in groupe)
        y1 = max(stats[i, 1] + stats[i, 3] for i in groupe)
        if sum(stats[i, 4] for i in groupe) < (5 * ep) ** 2:
            continue
        formes.append(Forme((float(x0 - ep), float(y0 - ep), float(x1 + ep), float(y1 + ep)), len(formes) + 1))
        vue = etiq[y0:y1, x0:x1]
        vue[np.isin(lab[y0:y1, x0:x1], list(groupe))] = len(formes)
    return etiq, formes


# ---------------------------------------------------------------------------
#: Mesuré sur 9 schémas : au moins 0,86 pour les flèches, au plus 0,81 pour le reste.
BASE_LARGE = 0.83


def _place_du_plus_large(forme, pointe, base, ep):
    """Où la forme est la plus large, de 0 (côté pointe) à 1 (côté base) : 0,5 pour un disque,
    traversé ou non par un trait ; près de 1 pour une flèche."""
    ys, xs = np.nonzero(forme)
    axe = (base - pointe) / max(1e-9, float(np.hypot(*(base - pointe))))
    t = (xs - pointe[0]) * axe[0] + (ys - pointe[1]) * axe[1]
    largeurs = np.bincount((t - t.min()).astype(int)).astype(float)
    larges = np.nonzero(largeurs > max(1.5 * ep, 0.25 * largeurs.max()))[0]
    if len(larges) < 3:
        return 0.5
    haut = np.nonzero(largeurs >= 0.9 * largeurs.max())[0]
    return float((haut.mean() - larges[0]) / (larges[-1] - larges[0]))


def _fleches(encre, ep, interdit):
    """[(pointe, milieu de la base, masque local)] des triangles pleins hors des formes."""
    r = max(2, int(np.ceil(ep / 2.0)) + 1)
    pleins = cv2.morphologyEx(encre, cv2.MORPH_OPEN, _disque(r))
    n, lab, stats, centres = cv2.connectedComponentsWithStats(pleins, connectivity=8)
    h, w = encre.shape
    trouvees = []
    for i in range(1, n):
        x, y, l, H, aire = stats[i]
        if aire < (2.2 * ep) ** 2 or aire > 0.01 * h * w or max(l, H) > 0.08 * max(h, w):
            continue
        cx, cy = centres[i]
        if interdit[int(cy), int(cx)]:
            continue
        # l'ouverture arrondit les coins : on revient au tracé d'origine, au voisinage du noyau
        m = 2 * r + 2
        ya, yb, xa, xb = max(0, y - m), min(h, y + H + m), max(0, x - m), min(w, x + l + m)
        noyau = (lab[ya:yb, xa:xb] == i).astype(np.uint8)
        forme = cv2.dilate(noyau, _disque(r)) & encre[ya:yb, xa:xb]
        pts = cv2.findNonZero(noyau)
        if pts is None or len(pts) < 6:
            continue
        aire_tri, tri = cv2.minEnclosingTriangle(pts.astype(np.float32))
        if tri is None or aire_tri <= 0 or aire / aire_tri < 0.62:
            continue
        tri = tri.reshape(3, 2) + (xa, ya)
        meilleur, score = None, None
        for q in range(3):
            pointe, base = tri[q], (tri[(q + 1) % 3] + tri[(q + 2) % 3]) / 2.0
            axe = base - pointe
            long_ = float(np.hypot(*axe))
            if long_ < 1:
                continue
            u = axe / long_
            # la ligne arrive par le milieu de la base : on la cherche juste derrière
            derriere = 0
            for d in np.arange(ep + 2, 3 * ep + 8, 1.0):
                p = base + u * d
                xi, yi = int(round(p[0])), int(round(p[1]))
                if 0 <= xi < w and 0 <= yi < h and encre[yi, xi]:
                    derriere += 1
            cote = float(np.hypot(*(tri[(q + 1) % 3] - tri[(q + 2) % 3])))
            s = (derriere, long_ / max(cote, 1.0))
            if score is None or s > score:
                meilleur, score = (pointe, base), s
        if meilleur is None or score[0] < 3:
            continue
        q = _place_du_plus_large(forme, meilleur[0] - (xa, ya), meilleur[1] - (xa, ya), ep)
        if q < BASE_LARGE:                           # pastille, point de jonction
            continue
        trouvees.append((np.array(meilleur[0]), np.array(meilleur[1]), (xa, ya, forme)))
    return trouvees


# ---------------------------------------------------------------------------
def _squelette(m):
    """Amincissement de Zhang et Suen (1984) : lignes d'un pixel. Seuls les pixels d'encre
    sont visités."""
    m = np.pad(m.astype(np.uint8), 1)
    larg = m.shape[1]
    plat = m.ravel()
    # P2..P9 : du voisin du haut, dans le sens horaire
    dec = np.array([-larg, -larg + 1, 1, larg + 1, larg, larg - 1, -1, -larg - 1])
    idx = np.flatnonzero(plat)
    while True:
        change = False
        for passe in (0, 1):
            v = plat[idx[:, None] + dec]
            b = v.sum(axis=1)
            a = ((v == 0) & (np.roll(v, -1, axis=1) == 1)).sum(axis=1)
            p2, p4, p6, p8 = v[:, 0], v[:, 2], v[:, 4], v[:, 6]
            if passe == 0:
                c = (p2 & p4 & p6 == 0) & (p4 & p6 & p8 == 0)
            else:
                c = (p2 & p4 & p8 == 0) & (p2 & p6 & p8 == 0)
            retire = (b >= 2) & (b <= 6) & (a == 1) & c
            if retire.any():
                plat[idx[retire]] = 0
                idx = idx[~retire]
                change = True
        if not change:
            return m[1:-1, 1:-1]


def _voisinage(pixels):
    """Voisins de chaque pixel ; une diagonale n'est pas comptée si un voisin droit y mène."""
    s = {}
    for (y, x) in pixels:
        droits = [(y + a, x + b) for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0)) if (y + a, x + b) in pixels]
        diag = [(y + a, x + b) for a, b in ((1, 1), (1, -1), (-1, 1), (-1, -1))
                if (y + a, x + b) in pixels and (y + a, x) not in pixels and (y, x + b) not in pixels]
        s[(y, x)] = droits + diag
    return s


def _parcours(pixels):
    """Chemin ordonné d'un segment (composante sans jonction) ; None s'il est fermé."""
    v = _voisinage(pixels)
    bouts = [p for p in pixels if len(v[p]) <= 1]
    if not bouts:
        return None
    chemin, vus = [bouts[0]], {bouts[0]}
    while True:
        suite = [q for q in v[chemin[-1]] if q not in vus]
        if not suite:
            return chemin
        chemin.append(suite[0])
        vus.add(suite[0])


def _segments(sq, ep):
    """(segments : listes de points (x, y), masque des nœuds étiqueté, nombre de nœuds)."""
    ys, xs = np.nonzero(sq)
    pixels = set(zip(ys.tolist(), xs.tolist()))
    v = _voisinage(pixels)
    jonctions = np.zeros(sq.shape, np.uint8)
    for (y, x), q in v.items():
        if len(q) >= 3:
            jonctions[y, x] = 1
    noeuds = cv2.dilate(jonctions, _disque(ep + 1)) if jonctions.any() else jonctions
    nn, lab_n = cv2.connectedComponents(noeuds, connectivity=8)
    reste = (sq & (1 - noeuds)).astype(np.uint8)
    ns, lab_s = cv2.connectedComponents(reste, connectivity=8)
    par = {}
    ys, xs = np.nonzero(reste)
    for y, x in zip(ys.tolist(), xs.tolist()):
        par.setdefault(int(lab_s[y, x]), set()).add((y, x))
    segs = []
    for px in par.values():
        c = _parcours(px)
        if c:
            segs.append([(x, y) for y, x in c])
    return segs, lab_n, nn


def _noeud_proche(lab_n, p):
    x, y = p
    vue = lab_n[max(0, y - 2):y + 3, max(0, x - 2):x + 3]
    k = vue[vue > 0]
    return int(k[0]) if k.size else 0


class _Union:
    def __init__(self):
        self.p = {}

    def racine(self, a):
        self.p.setdefault(a, a)
        while self.p[a] != a:
            a = self.p[a]
        return a

    def unir(self, a, b):
        self.p[self.racine(a)] = self.racine(b)


# ---------------------------------------------------------------------------
def analyser(image, textes, est_nom=lambda t: True, pseudo_formes=()):
    """``Traces`` de l'image. ``est_nom(texte)`` dit si un texte nomme un équipement ;
    ``pseudo_formes`` : fonction ([Forme]) -> boîtes de textes qui tiennent lieu de forme."""
    _verifier_cv2()
    encre = _retirer_textes(_encre(image), textes)
    ep = _epaisseur(encre)
    encre = _boucher(encre, (3 * ep) ** 2)
    etiq, formes = _formes(encre, ep, textes, est_nom)
    h, w = encre.shape
    for boite in (pseudo_formes(formes) if callable(pseudo_formes) else pseudo_formes):
        x0, y0, x1, y1 = (int(round(v)) for v in boite)
        formes.append(Forme(tuple(map(float, boite)), len(formes) + 1))
        vue = etiq[max(0, y0):max(0, y1), max(0, x0):max(0, x1)]
        vue[vue == 0] = len(formes)

    interieur = (etiq > 0).astype(np.uint8)
    interieur = cv2.morphologyEx(interieur, cv2.MORPH_CLOSE, _disque(ep + 1))
    # rien de ce qui est DANS une forme n'est une ligne (lettres restantes, dessin du symbole)
    contours, _ = cv2.findContours(interieur, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(interieur, contours, -1, 1, cv2.FILLED)
    # les angles d'un symbole contre son contour ne sont pas des flèches
    fleches = _fleches(encre, ep, cv2.dilate(interieur, _disque(1.5 * ep + 1)))
    traits = encre.copy()
    for pointe, base, (xa, ya, forme) in fleches:    # la pointe redevient un simple trait
        vue = traits[ya:ya + forme.shape[0], xa:xa + forme.shape[1]]
        vue[cv2.dilate(forme, np.ones((3, 3), np.uint8)) > 0] = 0
        recul = (base - pointe) / max(1.0, np.hypot(*(base - pointe))) * (2 * ep + 2)
        cv2.line(traits, tuple(int(round(v)) for v in base + recul), tuple(int(round(v)) for v in pointe),
                 1, max(2, int(round(ep))))
    traits[cv2.dilate(interieur, _disque(1.5 * ep + 3)) > 0] = 0
    n, lab, stats, _ = cv2.connectedComponentsWithStats(traits, connectivity=8)
    petits = np.maximum(stats[:, 2], stats[:, 3]) < 3 * ep + 3
    petits[0] = False
    traits[petits[lab]] = 0
    epais = cv2.distanceTransform(traits, cv2.DIST_L2, 5)
    segs, lab_n, nn = _segments(_squelette(traits), ep)

    # distance à la forme la plus proche, et laquelle
    if formes:
        dist, voronoi = cv2.distanceTransformWithLabels(
            (etiq == 0).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        table = np.zeros(voronoi.max() + 1, np.int32)
        ys, xs = np.nonzero(etiq)
        table[voronoi[ys, xs]] = etiq[ys, xs]
    portee = 5 * ep + 8

    def forme_en(p):
        if not formes:
            return None
        x, y = int(np.clip(p[0], 0, w - 1)), int(np.clip(p[1], 0, h - 1))
        return int(table[voronoi[y, x]]) - 1 if dist[y, x] <= portee else None

    # --- extrémités des segments : nœud, forme ou libre
    bouts = []
    for s in segs:
        paire = []
        for p in (s[0], s[-1]):
            k = _noeud_proche(lab_n, p)
            paire.append(("n", k) if k else ("f", forme_en(p)))
        bouts.append(paire)
    # barbules du squelette : courtes, libres, accrochées à un nœud
    garde = [i for i, s in enumerate(segs)
             if not (len(s) < 3 * ep + 4 and any(b == ("f", None) for b in bouts[i])
                     and any(b[0] == "n" for b in bouts[i]))
             # boucle minuscule du squelette sur un nœud
             and not (len(s) < 3 * ep + 4 and bouts[i][0][0] == "n" and bouts[i][0] == bouts[i][1])]

    # un nœud qui n'a gardé qu'une branche est une extrémité
    compte = {}
    for i in garde:
        for b in bouts[i]:
            if b[0] == "n":
                compte[b[1]] = compte.get(b[1], 0) + 1
    for i in garde:
        for b, p in ((0, segs[i][0]), (1, segs[i][-1])):
            if bouts[i][b][0] == "n" and compte[bouts[i][b][1]] == 1:
                bouts[i][b] = ("f", forme_en(p))

    # --- continuité aux nœuds
    lien = {}                                        # (segment, bout) -> sommet du graphe
    bras = {}
    for i in garde:
        for b in (0, 1):
            if bouts[i][b][0] == "n":
                bras.setdefault(bouts[i][b][1], []).append((i, b))
            else:
                lien[(i, b)] = ("e", i, b)
    for k, liste in bras.items():
        ys, xs = np.nonzero(lab_n == k)
        c = np.array([xs.mean(), ys.mean()])
        paires = _croisement(liste, segs, c, ep) if len(liste) == 4 else None
        if paires and epais[ys, xs].max() <= 1.1 * ep + 0.5:
            for q, paire in enumerate(paires):
                for ib in paire:
                    lien[ib] = ("x", k, q)
        else:
            for ib in liste:
                lien[ib] = ("n", k)

    aretes, union = {}, _Union()
    for i in garde:
        a, b = lien[(i, 0)], lien[(i, 1)]
        aretes[i] = (a, b, len(segs[i]))
        union.unir(a, b)
    groupes = {}
    for i in garde:
        groupes.setdefault(union.racine(aretes[i][0]), []).append(i)

    sens_fleches = {}                                # segment -> [(indice, +1 vers le bout 1 / -1)]
    arbres = [(i, np.array(segs[i])) for i in garde]
    for pointe, base, _m in fleches:
        milieu, dir_ = (pointe + base) / 2.0, pointe - base
        meilleur = None
        for i, pts in arbres:
            d = np.hypot(pts[:, 0] - milieu[0], pts[:, 1] - milieu[1])
            j = int(d.argmin())
            if meilleur is None or d[j] < meilleur[0]:
                meilleur = (float(d[j]), i, j)
        if meilleur is None or meilleur[0] > np.hypot(*dir_) + 2 * ep:
            continue
        _, i, j = meilleur
        pts = segs[i]
        a, b = pts[max(0, j - int(3 * ep) - 3)], pts[min(len(pts) - 1, j + int(3 * ep) + 3)]
        ps = (b[0] - a[0]) * dir_[0] + (b[1] - a[1]) * dir_[1]
        if ps:
            sens_fleches.setdefault(i, []).append((j, 1 if ps > 0 else -1))

    reseaux = []
    for membres in groupes.values():
        r = _reseau(membres, segs, bouts, lien, aretes, sens_fleches)
        touchees = {b.forme for b in r.bornes if b.forme is not None}
        # raccord en attente dessiné avec le symbole : un trait court qui ne mène nulle part
        longueur = sum(aretes[i][2] for i in membres)
        libre = any(b.forme is None for b in r.bornes)
        if len(touchees) > 1 or (touchees and libre and longueur > 8 * ep + 8):
            reseaux.append(r)
    return Traces(formes, reseaux, ep, encre)


def _croisement(liste, segs, centre, ep):
    """Deux paires de branches opposées, ou None si ce n'est pas un croisement."""
    dirs = []
    for i, b in liste:
        s = segs[i] if b == 0 else segs[i][::-1]
        p = np.array(s[min(len(s) - 1, int(3 * ep) + 4)]) - centre
        dirs.append(p / max(1e-9, np.hypot(*p)))
    for q in (1, 2, 3):
        autres = [r for r in (1, 2, 3) if r != q]
        if dirs[0] @ dirs[q] < -0.85 and dirs[autres[0]] @ dirs[autres[1]] < -0.85:
            return (liste[0], liste[q]), (liste[autres[0]], liste[autres[1]])
    return None


def _reseau(membres, segs, bouts, lien, aretes, sens_fleches):
    voisins = {}
    for i in membres:
        a, b, l = aretes[i]
        voisins.setdefault(a, []).append((b, i, l))
        voisins.setdefault(b, []).append((a, i, l))

    def distances(depart, sans):
        d, file = {depart: 0}, deque([depart])
        while file:
            u = file.popleft()
            for v, i, l in voisins.get(u, ()):
                if i != sans and d[u] + l < d.get(v, 1e18):
                    d[v] = d[u] + l
                    file.append(v)
        return d

    r = Reseau()
    sommets = {}
    for i in membres:
        for b in (0, 1):
            if bouts[i][b][0] == "f":
                p = segs[i][0] if b == 0 else segs[i][-1]
                r.bornes.append(Borne((float(p[0]), float(p[1])), bouts[i][b][1]))
                sommets[len(r.bornes) - 1] = lien[(i, b)]
    proche = {}
    for i in membres:
        for j, signe in sens_fleches.get(i, ()):
            a, b, l = aretes[i]
            aval, amont = (b, a) if signe > 0 else (a, b)
            d_aval, d_amont = (l - j, j) if signe > 0 else (j, l - j)
            da, dm = distances(aval, i), distances(amont, i)
            for k, s in sommets.items():
                for table, d0, sens in ((da, d_aval, "arrivee"), (dm, d_amont, "depart")):
                    if s in table and table[s] + d0 < proche.get(k, (1e18, None))[0]:
                        proche[k] = (table[s] + d0, sens)
    for k, (_, sens) in proche.items():
        r.bornes[k].sens = sens
    noeuds = [s for i in membres for s in aretes[i][:2] if s[0] == "n"]
    if noeuds:                                       # position d'un té : jonction la plus branchée
        s = max(set(noeuds), key=noeuds.count)
        pts = [segs[i][0] if lien[(i, 0)] == s else segs[i][-1] for i in membres
               if s in (lien[(i, 0)], lien[(i, 1)])]
    else:
        pts = [b.point for b in r.bornes] or [(0.0, 0.0)]
    r.centre = (float(np.mean([p[0] for p in pts])), float(np.mean([p[1] for p in pts])))
    return r
