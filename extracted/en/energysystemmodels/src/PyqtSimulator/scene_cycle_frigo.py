# -*- coding: utf-8 -*-
"""Rangement d'un cycle frigorifique, dans la disposition d'usage (demande de Zoheir du 24/12/2026) :

    condenseur en haut, évaporateur en bas, compresseur à droite, détendeur à gauche ;
    le fluide tourne dans le sens contraire des aiguilles d'une montre.

La hauteur d'un composant est son NIVEAU DE PRESSION : un compresseur (ou une pompe de solution)
monte d'un niveau, un détendeur redescend. Un cycle à deux étages, une cascade couplée par un
évapocondenseur ou une machine à absorption se rangent donc avec la même règle, les pressions
intermédiaires entre le haut et le bas. Seule la mise en page change, jamais le calcul.

Le rôle vient de l'attribut de classe ``LAYOUT_ROLE`` du nœud : « monte », « descend »,
« descend_droite » (vanne de solution), « condenseur », « evaporateur ».
"""
from collections import deque

#: Écarts d'affichage (px) : entre deux niveaux de pression, entre deux composants d'un niveau.
NIVEAU = 270.0
#: Avec un mélangeur posé entre deux compresseurs, sur la même verticale.
NIVEAU_AVEC_INJECTION = 370.0
#: Place d'un cadran de capteur.
CADRAN = 72.0
ECART = 62.0
ENTRE_CYCLES = 120.0
#: Capteur : distance entre le raccord de l'équipement et l'axe du capteur, et hauteur du piquage.
PIQUAGE_X = 34.0
PIQUAGE_Y = 18.0


def role(n):
    return getattr(type(n), "LAYOUT_ROLE", None)


def _lien(edge):
    """(raccord de sortie, raccord d'entrée) d'une liaison de fluide, ou None."""
    a, b = getattr(edge, "start_socket", None), getattr(edge, "end_socket", None)
    if a is None or b is None or a.node is b.node:
        return None
    if getattr(a, "is_input", False) and not getattr(b, "is_input", False):
        a, b = b, a
    if getattr(a, "socket_type", None) in (5, 7) or getattr(b, "socket_type", None) in (5, 7):
        return None
    return a, b


def _passes(n):
    """Nombre de circuits séparés du composant (2 pour un échangeur à deux entrées et deux sorties)."""
    fluide = [[s for s in c if getattr(s, "socket_type", None) not in (5, 7)]
              for c in (n.inputs, n.outputs)]
    return 2 if len(fluide[0]) == len(fluide[1]) == 2 else 1


def _cle(sock):
    """Circuit auquel appartient un raccord : un compresseur ou un détendeur en a un de chaque côté."""
    n = sock.node
    if role(n) in ("monte", "descend", "descend_droite"):
        return n, "entree" if getattr(sock, "is_input", False) else "sortie"
    return n, sock.index if _passes(n) == 2 else 0


def niveaux(noeuds, liens):
    """{circuit: niveau de pression entier, 0 = le plus bas}."""
    voisins = {}

    def relier(a, b, d):
        voisins.setdefault(a, []).append((b, d))
        voisins.setdefault(b, []).append((a, -d))
    for a, b in liens:
        relier(_cle(a), _cle(b), 0)
    for n in noeuds:
        if role(n) == "monte":
            relier((n, "entree"), (n, "sortie"), 1)
    cles = [c for c in voisins]
    groupes, de = [], {}
    for c in cles:
        if c in de:
            continue
        niveau, file_ = {c: 0}, deque([c])
        while file_:
            x = file_.popleft()
            for y, d in voisins[x]:
                if y not in niveau:
                    niveau[y] = niveau[x] + d
                    file_.append(y)
        bas = min(niveau.values())
        groupes.append({k: v - bas for k, v in niveau.items()})
        de.update({k: len(groupes) - 1 for k in niveau})
    decalage = {0: 0}
    attaches = []                                     # (groupe, groupe, écart de niveau)
    for n in noeuds:
        paires = []
        if role(n) in ("descend", "descend_droite"):
            paires = [((n, "entree"), (n, "sortie"), -1)]
        elif _passes(n) == 2 and role(n) is None:     # cascade : les deux circuits au même niveau
            paires = [((n, 0), (n, 1), 0)]
        for a, b, d in paires:
            if a in de and b in de and de[a] != de[b]:
                attaches.append((de[a], de[b], groupes[de[a]][a] + d - groupes[de[b]][b]))
    while len(decalage) < len(groupes):
        for g, h, d in attaches:
            if g in decalage and h not in decalage:
                decalage[h] = decalage[g] + d
                break
            if h in decalage and g not in decalage:
                decalage[g] = decalage[h] - d
                break
        else:
            decalage[next(i for i in range(len(groupes)) if i not in decalage)] = 0
    tous = {k: v + decalage[i] for i, g in enumerate(groupes) for k, v in g.items()}
    bas = min(tous.values(), default=0)
    return {k: v - bas for k, v in tous.items()}


def cycles(scene, piques):
    """Cycles frigorifiques de la scène : [(composants, liens)]. Il faut de quoi monter en pression,
    détendre et évaporer ; toute autre partie du schéma garde le rangement général."""
    liens = [x for x in map(_lien, getattr(scene, "edges", []) or [])
             if x and x[0].node not in piques and x[1].node not in piques]
    voisins = {}
    for a, b in liens:
        voisins.setdefault(a.node, []).append(b.node)
        voisins.setdefault(b.node, []).append(a.node)
    vus, out = set(), []
    for n in scene.nodes:
        if n in vus or n not in voisins:
            continue
        comp, file_ = [], deque([n])
        vus.add(n)
        while file_:
            x = file_.popleft()
            comp.append(x)
            for y in voisins[x]:
                if y not in vus:
                    vus.add(y)
                    file_.append(y)
        roles = {role(m) for m in comp}
        if {"monte", "descend", "evaporateur"} <= roles:
            comp.sort(key=list(scene.nodes).index)
            out.append((comp, [x for x in liens if x[0].node in set(comp)]))
    return out


def _distances(noeuds, liens, depart, arret):
    """Nombre de liaisons jusqu'au plus proche de `depart`, sans traverser `arret`."""
    voisins = {n: [] for n in noeuds}
    for a, b in liens:
        voisins[a.node].append(b.node)
        voisins[b.node].append(a.node)
    d, file_ = {n: 0 for n in depart}, deque(depart)
    while file_:
        x = file_.popleft()
        if d[x] and x in arret:
            continue
        for y in voisins[x]:
            if y not in d:
                d[y] = d[x] + 1
                file_.append(y)
    return d


def placer(noeuds, liens, taille):
    """{nœud: (x, y) du centre} ; `taille(n)` rend (largeur, hauteur) à réserver sur un niveau."""
    niveau = niveaux(noeuds, liens)
    de = {}
    for (n, _c), v in niveau.items():
        de.setdefault(n, []).append(v)
    rang = {n: sum(de[n]) / len(de[n]) for n in noeuds}
    monte = [n for n in noeuds if role(n) == "monte"]
    descend = [n for n in noeuds if role(n) == "descend"]
    droite = [n for n in noeuds if role(n) == "descend_droite"]
    cotes = set(monte + descend + droite)
    a, b = _distances(noeuds, liens, monte, cotes), _distances(noeuds, liens, descend, cotes)
    loin = len(noeuds)

    def vers_la_droite(n):
        p, q = a.get(n, loin), b.get(n, loin)
        return q / float(p + q) if p + q else 0.5
    # composant posé entre deux compresseurs (mélangeur d'injection) : sur la colonne de droite
    entre = [n for n in noeuds if n not in cotes and _passes(n) == 1
             and any(x.node in monte and y.node is n for x, y in liens)
             and any(x.node is n and y.node in monte for x, y in liens)]
    colonne = []
    for n in entre:
        if not any(rang[m] == rang[n] for m in colonne):
            colonne.append(n)
    rangs = {}
    for n in noeuds:
        if n not in cotes and n not in colonne:
            rangs.setdefault(rang[n], []).append(n)
    for r, liste in rangs.items():
        liste.sort(key=lambda n: (vers_la_droite(n), noeuds.index(n)))

    def largeur(liste):
        return sum(taille(n)[0] for n in liste) + ECART * (len(liste) + 1)
    haut = NIVEAU_AVEC_INJECTION if colonne else NIVEAU
    utile = max([largeur(l) for l in rangs.values()] + [260.0])
    pos = {}
    for r, liste in rangs.items():
        jeu = (utile - sum(taille(n)[0] for n in liste)) / (len(liste) + 1)
        x = jeu
        for n in liste:
            w = taille(n)[0]
            pos[n] = (x + w / 2.0, -r * haut)
            x += w + jeu

    def ranger(liste, x0, sens):
        """Colonnes successives, vers l'extérieur, des composants d'un même demi-niveau."""
        occupe = {}
        for n in sorted(liste, key=lambda n: (rang[n], noeuds.index(n))):
            k = occupe.get(rang[n], 0)
            occupe[rang[n]] = k + 1
            pos[n] = (x0 + sens * k * 215.0, -rang[n] * haut)
        return max(occupe.values(), default=0)
    k = ranger(monte, utile + 40.0, 1)
    ranger(droite, utile + 40.0 + 215.0 * k, 1)
    ranger(descend, -40.0, -1)
    for n in colonne:
        pos[n] = (utile + 40.0, -rang[n] * haut)
    return pos, rang, colonne


def _voisins_de(n):
    for sock in list(n.inputs) + list(n.outputs):
        for e in sock.edges:
            if e.start_socket is None or e.end_socket is None:
                continue
            autre = e.end_socket if e.start_socket is sock else e.start_socket
            if autre.node is not n and not e.grEdge._is_signal_edge():
                yield e, autre


def orienter(noeuds, piques, colonne):
    """Choisit pour chaque composant le quart de tour et le miroir qui donnent les liaisons les plus
    directes. Un composant du haut ou du bas reste horizontal ; ceux des côtés sont verticaux."""
    from NodeEditor.nodeeditor.orthogonal_route import outward, route_cost, simple_route

    def cout(n):
        total = 0.0
        for e, autre in _voisins_de(n):
            if autre.node in piques:
                continue
            e.updatePositions()
            s, t, calc = e.start_socket, e.end_socket, e.grEdge.pathCalculator
            p, q = tuple(e.grEdge.posSource), tuple(e.grEdge.posDestination)
            ra, rb = calc.symbol_rect(s), calc.symbol_rect(t)
            total += route_cost(simple_route(p, outward(p, ra, s.is_output), q,
                                             outward(q, rb, t.is_output), ra, rb), (ra, rb))
        return total

    from PyqtSimulator.scene_layout import orient_left_to_right, reset_orientation
    verticaux = {n for n in noeuds if role(n) in ("monte", "descend", "descend_droite")} | set(colonne)
    base = {}
    for n in noeuds:
        reset_orientation(n)
        orient_left_to_right(n)
        base[n] = float(getattr(n, "_rotation", 0.0) or 0.0)
        if n in verticaux and hasattr(n, "set_rotation"):
            sens = 90.0 if role(n) in ("descend", "descend_droite") else 270.0
            n.set_rotation((base[n] + sens) % 360.0)
    for _passe in range(3):
        change = False
        for n in noeuds:
            if not hasattr(n, "set_mirror"):
                continue
            avant, miroir, tour = cout(n), bool(n._mirror), float(n._rotation)
            meilleur = (avant - 1e-6, miroir, tour)
            tours = ({(base[n] + 90.0) % 360.0, (base[n] + 270.0) % 360.0} if n in verticaux
                     else {base[n]})
            for t in sorted(tours):
                for m in (False, True):
                    n.set_rotation(t)
                    n.set_mirror(m)
                    c = cout(n)
                    if c < meilleur[0] - 1e-6:
                        meilleur = (c, m, t)
            n.set_rotation(meilleur[2])
            n.set_mirror(meilleur[1])
            change |= meilleur[1:] != (miroir, tour)
        if not change:
            break


def poser_capteurs(piques, noeuds):
    """Capteurs piqués à côté du raccord qu'ils mesurent, hors de la tuyauterie : au-dessus d'une ligne
    horizontale, vers l'extérieur de la boucle pour une ligne verticale."""
    from NodeEditor.nodeeditor.orthogonal_route import outward
    from PyqtSimulator.scene_layout import node_visual_rect
    centre = sum(n.pos.x() for n in noeuds) / len(noeuds)
    rang = {}
    pris = []

    def boite(n, cadran=0.0):
        x, y, w, h = node_visual_rect(n)
        g = max(w, cadran)
        return n.pos.x() + x + w / 2.0 - g / 2.0, n.pos.y() + y, g, h

    def gene(b):
        return any(b[0] < c[0] + c[2] and c[0] < b[0] + b[2] and b[1] < c[1] + c[3] and c[1] < b[1] + b[3]
                   for c in pris)
    symboles = [boite(n) for n in noeuds]
    pris.extend(symboles)
    for s, hote in piques.items():
        if hote not in set(noeuds):
            continue
        for e, autre in _voisins_de(s):
            e.updatePositions()
            ici = e.start_socket if e.end_socket is autre else e.end_socket
            p = tuple(e.grEdge.posDestination if e.end_socket is autre else e.grEdge.posSource)
            u = outward(p, e.grEdge.pathCalculator.symbol_rect(autre), autre.is_output)
            cote = (hote, u)                  # deux sorties du même côté : capteurs côte à côte
            k = rang.get(cote, 0)
            rang[cote] = k + 1
            _x, _y, w, _h = node_visual_rect(s)
            if u[0]:
                but = (p[0] + u[0] * (PIQUAGE_X + k * CADRAN), p[1] - PIQUAGE_Y - 22.0 * k)
            else:
                dehors = 1.0 if hote.pos.x() >= centre else -1.0
                lx, _ly, lw, _lh = e.grEdge.pathCalculator.symbol_rect(autre)
                but = (p[0] + dehors * (lw / 2.0 + w / 2.0 + 8.0 + k * CADRAN),
                       p[1] + (-PIQUAGE_Y if u[1] < 0 else 4.0))
            q = s.getSocketPosition(ici.index, ici.position, ici.count_on_this_node_side)
            s.setPos(but[0] - q[0], but[1] - q[1])
            sens = u[0] or (1.0 if hote.pos.x() >= centre else -1.0)
            for _essai in range(4):              # place prise : un cadran plus loin
                if not gene(boite(s, CADRAN - 6.0)):
                    break
                s.setPos(s.pos.x() + sens * CADRAN, s.pos.y())
            pris.append(boite(s, CADRAN - 6.0))
            break


def ranger_cycles(scene, trouves, piques):
    """Range chaque cycle, côte à côte, coin haut-gauche en (0, 0). Rend (largeur, hauteur) occupées."""
    from PyqtSimulator.scene_layout import node_visual_rect
    x0 = y0 = bas = droite = 0.0
    total = len(trouves)
    par_ligne = total if total <= 3 else 3
    for i, (noeuds, liens) in enumerate(trouves):
        hotes = {}
        for s, h in piques.items():
            hotes[h] = hotes.get(h, 0) + 1

        def taille(n):
            w, h = node_visual_rect(n)[2:]
            nom = getattr(n.grNode, "_equipment_name_layout", lambda: None)()
            return max(w, nom[1].width() if nom else 0.0) + CADRAN * hotes.get(n, 0), h
        pos, _rang, colonne = placer(noeuds, liens, taille)

        def poser():
            for n in noeuds:
                x, y, w, h = node_visual_rect(n)
                n.setPos(pos[n][0] - x - w / 2.0, pos[n][1] - y - h / 2.0)
        poser()
        orienter(noeuds, piques, colonne)
        poser()
        aligner_raccords(noeuds, liens)
        siens = {s: h for s, h in piques.items() if h in set(noeuds)}
        poser_capteurs(siens, noeuds)
        groupe = noeuds + list(siens)
        boites = [(n.pos.x() + r[0], n.pos.y() + r[1], r[2], r[3])
                  for n in groupe for r in [node_visual_rect(n)]]
        gx, gy = min(b[0] for b in boites), min(b[1] for b in boites)
        gw = max(b[0] + b[2] for b in boites) - gx
        gh = max(b[1] + b[3] for b in boites) - gy
        if i and i % par_ligne == 0:
            x0, y0 = 0.0, bas + ENTRE_CYCLES
        for n in groupe:
            n.setPos(n.pos.x() - gx + x0, n.pos.y() - gy + y0)
        x0 += gw + ENTRE_CYCLES
        droite, bas = max(droite, x0 - ENTRE_CYCLES), max(bas, y0 + gh)
    return droite, bas


def aligner_raccords(noeuds, liens):
    """Met exactement en ligne les raccords presque alignés (symboles aux prises décentrées)."""
    ancres = set()
    for a, b in sorted(liens, key=lambda l: noeuds.index(l[0].node)):
        def position(s):
            x, y = s.node.getSocketPosition(s.index, s.position, s.count_on_this_node_side)[:2]
            return s.node.pos.x() + x, s.node.pos.y() + y
        (x1, y1), (x2, y2) = position(a), position(b)
        dx, dy = x1 - x2, y1 - y2
        for n, sens in ((b.node, 1.0), (a.node, -1.0)):
            if n in ancres:
                continue
            if 0.0 < abs(dy) <= 24.0 and abs(dx) > 40.0:
                n.setPos(n.pos.x(), n.pos.y() + sens * dy)
            elif 0.0 < abs(dx) <= 24.0 and abs(dy) > 40.0:
                n.setPos(n.pos.x() + sens * dx, n.pos.y())
            else:
                break
            ancres.update((a.node, b.node))
            break
