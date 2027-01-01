# -*- coding: utf-8 -*-
"""Arrangement automatique d'un schéma (10/11/2026).

Demande : un bouton qui range les nœuds selon leurs branchements, sans écarts
inutiles, et cadre le modèle à l'écran.

Méthode : un tracé EN COUCHES (famille de Sugiyama), celle des schémas de
procédé qui se lisent de gauche à droite.

1. Les liaisons orientent le graphe (sortie -> entrée). Une boucle fermée est
   ouverte sur sa liaison de retour, trouvée par un parcours en profondeur :
   elle sera dessinée « à rebours », le reste du cycle se lit dans le sens du
   fluide.
2. Chaque nœud reçoit une COUCHE (colonne) : le plus long chemin depuis une
   source. Une source est ensuite rapprochée de son premier consommateur, pour
   qu'une alimentation tardive ne reste pas plaquée à gauche de l'écran.
3. Dans chaque colonne, l'ordre vertical suit le barycentre des voisins
   (balayages aller et retour) : c'est ce qui limite les croisements.
4. Les ordonnées alignent chaque nœud sur ses voisins, puis écartent ce qui se
   chevauche de `gap_y`, pas plus.
5. Un schéma très allongé (longue chaîne) est replié en bandes lues comme un
   texte, pour approcher les proportions d'un écran.
6. Les parties non reliées entre elles sont empilées ; les nœuds sans aucune
   liaison (notes de texte) sont rangés en ligne dessous.

`compute_layout` ne dépend d'aucune bibliothèque graphique : elle travaille sur
des identifiants, des tailles et des couples (amont, aval), et se teste sans
fenêtre. `arrange_scene` l'applique à une scène NodeEditor.

Orientation : les symboles sont remis à l'endroit (le schéma se lit de gauche
à droite), puis retournés en miroir quand leurs branchements arrivent de
l'autre côté -- voir `arrange_scene`.

Instruments PIQUÉS (12/11/2026) : un capteur ou un afficheur relié à UN seul
composant n'est pas un maillon de la ligne. Rangé dans la colonne suivante
comme les autres, il s'alignait dans le sens du fluide et ses liaisons
couraient en longs traits verticaux superposés. Il est désormais posé AU-DESSUS
de son point de piquage, liaison perpendiculaire à la ligne ; son composant
hôte réserve la place (largeur à sa droite, hauteur au-dessus de la ligne).
Voir `attached_satellites` et le paramètre `satellites` de `compute_layout`.

Ce n'est pas un routage : les liaisons gardent le tracé que l'éditeur leur
donne. Les paramètres d'espacement sont des choix d'affichage, pas des données.
"""

#: Espace libre entre deux colonnes, puis entre deux nœuds d'une colonne (px).
#: Resserrés le 16/11/2026 (demande de Zoheir : « rapprocher les nœuds,
#: réduire les liaisons au minimum ») : 70 et 45 px auparavant.
GAP_X = 35.0
GAP_Y = 25.0
#: Espace entre deux parties du schéma non reliées entre elles (px).
GAP_COMPONENT = 50.0
#: Rapport largeur/hauteur visé quand un long schéma est replié en bandes :
#: celui d'un écran large. En deçà de `WRAP_MIN_RATIO`, on ne replie pas.
TARGET_RATIO = 1.8
WRAP_MIN_RATIO = 3.5
#: Largeur en deçà de laquelle une chaîne reste sur UNE ligne, même très
#: allongée : elle tient à l'écran à l'échelle 1, la replier la rendrait moins
#: lisible (un turboréacteur de 7 composants fait 924 px).
WRAP_MIN_WIDTH = 1800.0
#: Repli : tolérance sur la largeur d'une bande autour de la largeur visée,
#: dans laquelle on cherche la frontière la moins traversée (16/11/2026).
WRAP_WIDTH_SLACK = 0.3
#: Instrument piqué : espace entre la ligne et l'instrument, puis entre deux
#: instruments du même composant, ou entre l'instrument et son hôte (px).
SAT_CLEAR = 16.0
SAT_GAP = 12.0
#: Coude (16/11/2026, demande de Zoheir) : décalage vertical du symbole hors
#: de la ligne, pour que ses deux liaisons forment un ANGLE et que le schéma
#: montre où la tuyauterie tourne. Choix d'affichage, pas une donnée.
BEND_SHIFT = 24.0
#: Balayages barycentriques (ordre) et passes d'alignement (ordonnées).
ORDER_SWEEPS = 6
#: Minimisation des croisements : balayages au plus, arrêt après
#: `ORDER_PATIENCE` balayages sans progrès, passes de transposition au plus.
ORDER_SWEEPS_MAX = 24
ORDER_PATIENCE = 4
TRANSPOSE_PASSES = 4
#: Hauteur réservée dans une colonne au couloir d'une liaison qui la traverse
#: (nœud virtuel ; choix d'affichage).
VIRTUAL_HEIGHT = 6.0
ALIGN_PASSES = 4


def _composantes(ids, voisins):
    vus, sortie = set(), []
    for depart in ids:
        if depart in vus:
            continue
        comp, pile = [], [depart]
        vus.add(depart)
        while pile:
            n = pile.pop()
            comp.append(n)
            for v in voisins[n]:
                if v not in vus:
                    vus.add(v)
                    pile.append(v)
        sortie.append(sorted(comp, key=ids.index))
    return sortie


def _sans_retours(ids, aval):
    """Liaisons de retour (celles qui ferment un cycle) retirées : DFS itératif."""
    BLANC, GRIS, NOIR = 0, 1, 2
    couleur = {n: BLANC for n in ids}
    garde = {n: [] for n in ids}
    for racine in ids:
        if couleur[racine] != BLANC:
            continue
        pile = [(racine, iter(aval[racine]))]
        couleur[racine] = GRIS
        while pile:
            n, it = pile[-1]
            for v in it:
                if couleur[v] == GRIS:
                    continue                      # liaison de retour : ouverte
                garde[n].append(v)
                if couleur[v] == BLANC:
                    couleur[v] = GRIS
                    pile.append((v, iter(aval[v])))
                    break
            else:
                couleur[n] = NOIR
                pile.pop()
    return garde


def _couches(ids, aval):
    """Couche de chaque nœud d'un graphe SANS cycle : plus long chemin."""
    amont = {n: [] for n in ids}
    for n in ids:
        for v in aval[n]:
            amont[v].append(n)
    degre = {n: len(amont[n]) for n in ids}
    file = [n for n in ids if degre[n] == 0]
    couche, ordre = {n: 0 for n in ids}, []
    while file:
        n = file.pop(0)
        ordre.append(n)
        for v in aval[n]:
            couche[v] = max(couche[v], couche[n] + 1)
            degre[v] -= 1
            if degre[v] == 0:
                file.append(v)
    # une source est rapprochée de son premier consommateur
    for n in reversed(ordre):
        if not amont[n] and aval[n]:
            couche[n] = min(couche[v] for v in aval[n]) - 1
    decalage = min(couche.values()) if couche else 0
    return {n: c - decalage for n, c in couche.items()}, amont


#: Prises des nœuds à plusieurs sorties ou entrées (distributeur, collecteur,
#: té) : {(amont, aval): (hauteur relative de la prise de sortie, de la prise
#: d'entrée)}, 0 = haut du symbole, 1 = bas. Renseigné par `compute_layout`
#: (paramètre `ports`) le temps d'un rangement.
_PRISES = {}
#: Poids de la hauteur de prise devant le rang (< 1 : départage au sein d'un
#: même voisin, sans changer l'ordre entre voisins différents).
PORT_WEIGHT = 0.8


def _prise(a, b, cote):
    """Hauteur relative (-0.5 .. 0.5) de la prise de la liaison a -> b, côté
    `cote` (0 = sortie de a, 1 = entrée de b) ; 0 sans information."""
    f = _PRISES.get((a, b))
    if f is None:
        g = _PRISES.get((b, a))
        if g is None:
            return 0.0
        f = (g[1], g[0])
    v = f[cote]
    return 0.0 if v is None else float(v) - 0.5


def _croisements_entre(gauche, droite, liens, prises=None):
    """Croisements des liaisons entre deux colonnes voisines (ordres donnés).
    Avec `prises` {(a, b): (dy_sortie, dy_entrée)}, la hauteur des prises d'un
    même nœud départage ses liaisons (un distributeur ne croise pas ses
    propres départs s'ils vont dans l'ordre de ses prises)."""
    prises = prises or {}
    pos = {n: i for i, n in enumerate(droite)}
    paires = []
    for i, n in enumerate(gauche):
        for v in liens.get(n, ()):
            if v in pos:
                fo, fi = prises.get((n, v), (0.0, 0.0))
                paires.append((i + PORT_WEIGHT * fo, pos[v] + PORT_WEIGHT * fi))
    paires.sort()
    total = 0
    for k in range(len(paires)):
        for m in range(k + 1, len(paires)):
            if paires[k][0] != paires[m][0] and paires[k][1] > paires[m][1]:
                total += 1
    return total


def _ordonner(colonnes, aval, couche):
    """Ordre vertical de chaque colonne, en limitant les croisements de liaisons
    (méthode de Sugiyama, 16/11/2026 -- demande de Zoheir : « éviter les
    croisements de flux »).

    * une liaison qui saute des colonnes passe par des nœuds VIRTUELS, un par
      colonne traversée : elle compte dans l'ordre de chaque colonne qu'elle
      traverse (avant, elle était ignorée et coupait les autres) ;
    * balayages alternés au barycentre des voisins, puis TRANSPOSITION :
      deux voisins de colonne sont échangés si cela retire des croisements ;
    * le MEILLEUR ordre rencontré (croisements comptés) est gardé, pas le
      dernier ; arrêt à zéro croisement ou après `ORDER_PATIENCE` balayages
      sans progrès.
    Déterministe : mêmes données, même ordre. `colonnes` est modifiée sur place."""
    nb = len(colonnes)
    cols = [list(c) for c in colonnes]
    bas, haut = {}, {}                           # liens vers la colonne suivante / précédente
    prises = {}                                  # (a, b) -> hauteurs relatives des prises
    virtuel = 0
    for n in [x for c in colonnes for x in c]:
        for v in aval.get(n, ()):
            chaine, c0 = [n], couche[n]
            for c in range(c0 + 1, couche[v]):
                virtuel += 1
                d = ("__virtuel__", virtuel)
                cols[c].append(d)
                chaine.append(d)
            chaine.append(v)
            fo, fi = _prise(n, v, 0), _prise(n, v, 1)
            segments = list(zip(chaine, chaine[1:]))
            for k, (a, b) in enumerate(segments):
                bas.setdefault(a, []).append(b)
                haut.setdefault(b, []).append(a)
                prises[(a, b)] = (fo if k == 0 else 0.0,
                                  fi if k == len(segments) - 1 else 0.0)

    def total():
        return sum(_croisements_entre(cols[c], cols[c + 1], bas, prises) for c in range(nb - 1))

    def rangs():
        return {n: i for col in cols for i, n in enumerate(col)}

    def trier(c, voisins):
        r = rangs()
        col = cols[c]
        def cle(n):
            # rang du voisin + hauteur de la prise par laquelle il est relié
            v = [r[x] + PORT_WEIGHT * (prises.get((x, n), (0.0, 0.0))[0] if voisins is haut
                                       else prises.get((n, x), (0.0, 0.0))[1])
                 for x in voisins.get(n, ()) if x in r]
            return (sum(v) / len(v)) if v else r[n]
        col.sort(key=lambda n: (cle(n), r[n]))

    def local(c, i):
        """Croisements touchant la colonne c (avec ses deux voisines)."""
        t = 0
        if c > 0:
            t += _croisements_entre(cols[c - 1], cols[c], bas, prises)
        if c < nb - 1:
            t += _croisements_entre(cols[c], cols[c + 1], bas, prises)
        return t

    def transposer():
        progres = True
        tours = 0
        while progres and tours < TRANSPOSE_PASSES:
            progres, tours = False, tours + 1
            for c in range(nb):
                col = cols[c]
                if len(col) < 2:
                    continue
                for i in range(len(col) - 1):
                    avant = local(c, i)
                    col[i], col[i + 1] = col[i + 1], col[i]
                    if local(c, i) < avant:
                        progres = True
                    else:
                        col[i], col[i + 1] = col[i + 1], col[i]

    meilleur = [list(c) for c in cols]
    score = total()
    sans_progres = 0
    for balayage in range(ORDER_SWEEPS_MAX):
        if score == 0:
            break
        if balayage % 2 == 0:
            for c in range(1, nb):
                trier(c, haut)
        else:
            for c in range(nb - 2, -1, -1):
                trier(c, bas)
        transposer()
        t = total()
        if t < score:
            meilleur, score, sans_progres = [list(c) for c in cols], t, 0
        else:
            sans_progres += 1
            if sans_progres >= ORDER_PATIENCE:
                break
    for c in range(nb):
        colonnes[c][:] = [n for n in meilleur[c]
                          if not (isinstance(n, tuple) and n and n[0] == "__virtuel__")]
    return score, meilleur, bas, haut


def _est_virtuel(n):
    return isinstance(n, tuple) and len(n) == 2 and n[0] == "__virtuel__"


def _orientation_en_u(ids, aval):
    """Liaisons réorientées pour le TRACÉ d'un réseau à collecteur retour en U.

    Un collecteur retour revient vers son départ (retour direct) : lu de
    gauche à droite, il se place après tout l'aller et chaque barreau
    (circuit entre un piquage aller et son piquage retour) le rejoint par une
    longue liaison qui coupe les autres. Ici, une liaison est tracée dans le
    sens des DISTANCES au départ (parcours en largeur, sans tenir compte du
    sens) : le piquage retour d'un circuit se place à côté de son circuit et
    le collecteur retour se lit de droite à gauche, sous l'aller, comme sur
    un schéma de principe. Le sens du fluide n'est pas modifié."""
    voisins = {n: set() for n in ids}
    entrants = {n: 0 for n in ids}
    for a in ids:
        for b in aval.get(a, ()):
            if b in voisins and b != a:
                voisins[a].add(b); voisins[b].add(a); entrants[b] += 1
    departs = [n for n in ids if entrants[n] == 0] or [ids[0]]
    dist = {n: 0 for n in departs}
    file_ = list(departs)
    while file_:
        x = file_.pop(0)
        for y in sorted(voisins[x], key=ids.index):
            if y not in dist:
                dist[y] = dist[x] + 1
                file_.append(y)
    nouveau = {n: [] for n in ids}
    for a in ids:
        for b in aval.get(a, ()):
            if b not in dist or a not in dist:
                continue
            if dist[b] < dist[a]:
                nouveau[b].append(a)
            else:
                nouveau[a].append(b)
    return nouveau


def _boucle_simple(ids, aval):
    """Ordre des composants d'un cycle fermé (chacun a UN amont et UN aval), ou None."""
    if len(ids) < 3 or any(len(aval.get(n, ())) != 1 for n in ids):
        return None
    ordre = [ids[0]]
    while True:
        suivant = aval[ordre[-1]][0]
        if suivant == ids[0]:
            return ordre if len(ordre) == len(ids) else None
        if suivant in ordre:
            return None
        ordre.append(suivant)


#: Cycle fermé : espace entre l'aller (en haut) et le retour (en bas), en px.
LOOP_GAP = 90.0


def _placer_boucle(ordre, tailles, gap_x):
    """Cycle fermé dessiné en BOUCLE, dans le sens des aiguilles d'une montre
    (demande de Zoheir du 23/12/2026) : l'aller se lit en haut de gauche à
    droite, le retour en bas de droite à gauche. En ligne, la liaison qui
    ferme le cycle passait à travers tous les composants. Les symboles du
    retour sont ensuite retournés en miroir par `orient_to_flow`."""
    haut = ordre[:(len(ordre) + 1) // 2]
    bas = ordre[len(haut):][::-1]                    # de gauche à droite

    def largeur(rang):
        return sum(tailles[n][0] for n in rang) + gap_x * (len(rang) - 1)

    total = max(largeur(haut), largeur(bas))
    positions, y = {}, 0.0
    for rang in (haut, bas):
        h = max(tailles[n][1] for n in rang)
        jeu = total - largeur(rang)
        # un rang plus court s'étale : ses extrémités restent à l'aplomb de l'autre
        entre = jeu / (len(rang) - 1) if len(rang) > 1 else 0.0
        x = 0.0 if len(rang) > 1 else jeu / 2.0
        for n in rang:
            positions[n] = (x + tailles[n][0] / 2.0, y + h / 2.0)
            x += tailles[n][0] + gap_x + entre
        y += h + LOOP_GAP
    return positions


def _placer_composante(ids, aval, tailles, gap_x, gap_y):
    """{id: (x_centre, y_centre)} d'une partie connexe, coin haut-gauche en (0, 0).

    Deux tracés sont essayés -- dans le sens du fluide, et avec les collecteurs
    retour en U (`_orientation_en_u`) -- et celui qui croise le moins de
    liaisons est gardé (à égalité, le sens du fluide). Un cycle fermé simple
    se dessine en boucle (`_placer_boucle`)."""
    boucle = _boucle_simple(ids, aval)
    if boucle:
        return _placer_boucle(boucle, tailles, gap_x)
    direct, score_d = _placer_oriente(ids, aval, tailles, gap_x, gap_y)
    if score_d == 0:
        return direct
    en_u, score_u = _placer_oriente(ids, _orientation_en_u(ids, aval), tailles, gap_x, gap_y)
    return en_u if score_u < score_d else direct


def _placer_oriente(ids, aval, tailles, gap_x, gap_y):
    """Placement d'une partie connexe selon l'orientation `aval` ; rend aussi
    le nombre de croisements de liaisons entre colonnes voisines."""
    liens_reels = [(a, b) for a in ids for b in aval.get(a, ()) if b != a]
    acyclique = _sans_retours(ids, aval)
    couche, amont = _couches(ids, acyclique)
    nb = max(couche.values()) + 1
    colonnes = [[n for n in ids if couche[n] == c] for c in range(nb)]

    # 3. ordre dans les colonnes : minimisation des croisements (16/11/2026)
    score, etendues, bas, haut = _ordonner(colonnes, acyclique, couche)
    # Les nœuds VIRTUELS d'une liaison qui saute des colonnes restent pour le
    # placement : ils réservent un COULOIR dans chaque colonne traversée. Sans
    # eux, la liaison filait tout droit à travers les nœuds et les liaisons
    # des colonnes intermédiaires. Retirés à la fin.
    reels = colonnes
    colonnes = etendues
    tailles = dict(tailles)
    for col in colonnes:
        for n in col:
            if _est_virtuel(n):
                tailles[n] = (0.0, VIRTUAL_HEIGHT)
    ids = [n for col in colonnes for n in col]
    acyclique = {n: list(bas.get(n, ())) for n in ids}
    amont = {n: list(haut.get(n, ())) for n in ids}

    # abscisses : une colonne a la largeur de son nœud le plus large
    x_centre, x = {}, 0.0
    for col in colonnes:
        largeur = max(tailles[n][0] for n in col)
        for n in col:
            x_centre[n] = x + largeur / 2.0
        x += largeur + gap_x

    # 4. ordonnées : empilement, puis alignement sur les voisins
    y = {}
    for col in colonnes:
        curseur = 0.0
        for n in col:
            y[n] = curseur + tailles[n][1] / 2.0
            curseur += tailles[n][1] + gap_y

    # Nœuds « guides » : ceux de la ligne principale. Un nœud traversé (au
    # moins deux liaisons) en est un ; l'extrémité de la ligne aussi -- parmi
    # les successeurs d'un nœud, celui qui mène le plus loin (à égalité, le
    # premier branché). Un capteur piqué sur la ligne n'en est pas un.
    profondeur = {}
    for col in reversed(colonnes):
        for n in col:
            profondeur[n] = 1 + max([profondeur[v] for v in acyclique[n]] or [-1])
    guide = {n: len(amont[n]) + len(acyclique[n]) >= 2 for n in ids}
    for n in ids:
        if acyclique[n]:
            guide[max(acyclique[n], key=lambda v: profondeur[v])] = True

    def aligner(col, voisins):
        souhait = {}
        for n in col:
            # un nœud s'aligne sur ses voisins TRAVERSÉS s'il en a : la ligne
            # principale ne dévie pas vers le capteur piqué sur elle.
            v = ([y[x] for x in voisins[n] if guide[x]]
                 or [y[x] for x in voisins[n]])
            souhait[n] = (sum(v) / len(v)) if v else y[n]
        # l'ordre de la colonne est conservé ; on écarte ce qui se chevauche
        pos = []
        for n in col:
            haut = souhait[n] - tailles[n][1] / 2.0
            if pos:
                precedent = pos[-1]
                mini = y[precedent] + tailles[precedent][1] / 2.0 + gap_y
                haut = max(haut, mini)
            y[n] = haut + tailles[n][1] / 2.0
            pos.append(n)
        # recentrage : l'écartement vers le bas ne doit pas décaler la colonne.
        # Il se règle sur les nœuds TRAVERSÉS (au moins deux liaisons) quand
        # il y en a : une ligne principale reste droite, et c'est le capteur
        # ou la sortie piquée dessus qui s'écarte. Réglé sur tous les nœuds,
        # chaque piquage décalait la ligne d'un demi-pas (escalier).
        guides = [n for n in col if guide[n]] or col
        derive = sum(y[n] - souhait[n] for n in guides) / len(guides)
        for n in col:
            y[n] -= derive

    for passe in range(ALIGN_PASSES):
        if passe % 2 == 0:
            for col in colonnes[1:]:
                aligner(col, amont)
        else:
            for col in reversed(colonnes[:-1]):
                aligner(col, acyclique)

    haut = min(y[n] - tailles[n][1] / 2.0 for n in ids if not _est_virtuel(n))
    positions = {n: (x_centre[n], y[n] - haut) for n in ids if not _est_virtuel(n)}
    return _replier(positions, reels, tailles, gap_x, gap_y, liens_reels), score


def _replier(positions, colonnes, tailles, gap_x, gap_y, liens=None):
    """Replie un schéma très allongé en BANDES lues comme un texte : de gauche
    à droite, puis à la ligne. Une chaîne de 150 composants en ligne mesure
    20 000 px : aucun écran ne l'affiche lisiblement.

    Le nombre de bandes est celui qui rapproche le plus le rapport
    largeur/hauteur de `TARGET_RATIO`. Les colonnes ne sont jamais coupées.

    Où plier (16/11/2026, « ne replier qu'entre deux tés ») : parmi les
    frontières de colonnes dont la bande reste dans ±`WRAP_WIDTH_SLACK` de la
    largeur visée, celle que traversent le MOINS de liaisons (`liens`) -- la
    ligne principale seule plutôt qu'au milieu d'une dérivation, dont toutes
    les liaisons repartiraient d'une bande à l'autre. À égalité, la plus
    proche de la largeur visée."""
    def etendue(noeuds):
        g = min(positions[n][0] - tailles[n][0] / 2.0 for n in noeuds)
        d = max(positions[n][0] + tailles[n][0] / 2.0 for n in noeuds)
        h = min(positions[n][1] - tailles[n][1] / 2.0 for n in noeuds)
        b = max(positions[n][1] + tailles[n][1] / 2.0 for n in noeuds)
        return g, d, h, b

    tous = [n for col in colonnes for n in col]
    g, d, h, b = etendue(tous)
    largeur, hauteur = d - g, b - h
    if (len(colonnes) < 4 or largeur <= WRAP_MIN_WIDTH
            or largeur <= WRAP_MIN_RATIO * max(hauteur, 1.0)):
        return positions

    rang = {n: i for i, col in enumerate(colonnes) for n in col}
    coupe = [0] * len(colonnes)                     # liaisons traversant la frontière j|j+1
    for a, b in (liens or ()):
        if a in rang and b in rang and rang[a] != rang[b]:
            for j in range(min(rang[a], rang[b]), max(rang[a], rang[b])):
                coupe[j] += 1
    gauches = [min(positions[n][0] - tailles[n][0] / 2.0 for n in col) for col in colonnes]
    droites = [max(positions[n][0] + tailles[n][0] / 2.0 for n in col) for col in colonnes]

    def repartir_regulier(k):
        """Colonnes réparties en k bandes de largeurs voisines (repli dès que
        la largeur visée est dépassée)."""
        cible, bandes, courante = largeur / k, [], []
        debut = g
        for i, col in enumerate(colonnes):
            if courante and droites[i] - debut > cible and len(bandes) < k - 1:
                bandes.append(courante)
                courante = []
                debut = gauches[i]
            courante.append(col)
        bandes.append(courante)
        return bandes

    def repartir(k):
        """Colonnes réparties en k bandes de largeurs voisines, pliées là où
        le moins de liaisons passent d'une bande à l'autre."""
        cible, bandes, i, nb = largeur / k, [], 0, len(colonnes)
        while i < nb - 1 and len(bandes) < k - 1:
            debut = gauches[i]
            cands = [j for j in range(i, nb - 1)
                     if (1.0 - WRAP_WIDTH_SLACK) * cible <= droites[j] - debut <= (1.0 + WRAP_WIDTH_SLACK) * cible]
            if cands:
                j = min(cands, key=lambda j: (coupe[j], abs(droites[j] - debut - cible)))
            else:
                sous = [j for j in range(i, nb - 1) if droites[j] - debut <= cible]
                j = sous[-1] if sous else i
            bandes.append(colonnes[i:j + 1])
            i = j + 1
        if i < nb:
            bandes.append(colonnes[i:])
        return bandes

    def dimensions(bandes):
        w = h_tot = 0.0
        for bande in bandes:
            bg, bd, bh, bb = etendue([n for col in bande for n in col])
            w = max(w, bd - bg)
            h_tot += (bb - bh) + 2.0 * gap_y
        return w, h_tot - 2.0 * gap_y

    def plier(bandes):
        return _placer_bandes(positions, bandes, tailles, gap_y, etendue)

    meilleur, ecart_min = None, None
    for k in range(2, min(len(colonnes), 40) + 1):
        bandes = repartir_regulier(k)
        w, h_tot = dimensions(bandes)
        ecart = abs(w / max(h_tot, 1.0) - TARGET_RATIO)
        if ecart_min is None or ecart < ecart_min:
            meilleur, ecart_min, k_retenu = bandes, ecart, k
    # Deux façons de plier en k_retenu bandes : régulière, ou à la frontière la
    # moins traversée. Celle dont le tracé (segments entre centres des nœuds)
    # croise le moins de liaisons est gardée ; à égalité, la régulière.
    if liens:
        variante = repartir(k_retenu)
        if variante != meilleur:
            if _croisements_traces(plier(variante), liens) < _croisements_traces(plier(meilleur), liens):
                meilleur = variante
    return plier(meilleur)
    # Bandes en SERPENTIN (16/11/2026, « éviter les croisements de flux ») :
    # une bande sur deux se lit de droite à gauche. La liaison qui passe d'une
    # bande à la suivante descend alors à la verticale, au bout de la bande ;
    # lue comme un texte, elle repartait en diagonale de la fin de la bande au
    # début de la suivante et coupait toute la bande (21 croisements sur 55
    # mesurés sur un réseau de 338 nœuds). Les symboles des bandes retournées
    # sont mis en miroir par `orient_to_flow`.
def _placer_bandes(positions, bandes, tailles, gap_y, etendue):
    """Pose les bandes en serpentin (voir `_replier`)."""
    replie, curseur, sortie = {}, 0.0, None
    for k, bande in enumerate(bandes):
        noeuds = [n for col in bande for n in col]
        _bg, _bd, bh, bb = etendue(noeuds)
        premiere = positions[bande[0][0]][0]          # centre de la 1re colonne
        derniere = positions[bande[-1][0]][0]         # centre de la dernière
        sens = 1.0 if k % 2 == 0 else -1.0
        # la 1re colonne de la bande se pose à la verticale de la dernière
        # colonne de la bande précédente
        origine = 0.0 if sortie is None else sortie
        for n in noeuds:
            x = origine + sens * (positions[n][0] - premiere)
            replie[n] = (x, positions[n][1] - bh + curseur)
        sortie = origine + sens * (derniere - premiere)
        curseur += (bb - bh) + 2.0 * gap_y
    gauche = min(replie[n][0] - tailles[n][0] / 2.0 for n in replie)
    return {n: (x - gauche, y) for n, (x, y) in replie.items()}


def _croisements_traces(positions, liens):
    """Nombre de paires de liaisons dont les segments (centre à centre) se
    coupent, liaisons d'un même nœud exclues : mesure approchée du tracé."""
    segs = [(a, b, positions[a], positions[b]) for a, b in liens if a in positions and b in positions]

    def o(p, q, r):
        v = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        return 0 if abs(v) < 1e-9 else (1 if v > 0 else -1)
    total = 0
    for i in range(len(segs)):
        a1, b1, p1, q1 = segs[i]
        for j in range(i + 1, len(segs)):
            a2, b2, p2, q2 = segs[j]
            if a1 in (a2, b2) or b1 in (a2, b2):
                continue
            if (max(p1[0], q1[0]) < min(p2[0], q2[0]) or max(p2[0], q2[0]) < min(p1[0], q1[0])
                    or max(p1[1], q1[1]) < min(p2[1], q2[1]) or max(p2[1], q2[1]) < min(p1[1], q1[1])):
                continue
            if o(p1, q1, p2) * o(p1, q1, q2) < 0 and o(p2, q2, p1) * o(p2, q2, q1) < 0:
                total += 1
    return total


def attached_satellites(ids, edges, satellites):
    """{instrument: hôte} des instruments PIQUÉS : ceux de `satellites` qui ne
    sont reliés qu'à UN composant, lequel n'est pas lui-même un instrument.
    Un capteur qui alimente aussi un régulateur a deux voisins : c'est un
    maillon, il reste rangé avec les autres."""
    satellites = set(satellites or ())
    connus = set(ids)
    voisins = {n: [] for n in ids}
    for a, b in edges:
        if a == b or a not in connus or b not in connus:
            continue
        if b not in voisins[a]:
            voisins[a].append(b)
        if a not in voisins[b]:
            voisins[b].append(a)
    return {s: voisins[s][0] for s in ids
            if s in satellites and len(voisins[s]) == 1
            and voisins[s][0] not in satellites}


def compute_layout(ids, edges, sizes, gap_x=GAP_X, gap_y=GAP_Y,
                   gap_component=GAP_COMPONENT, satellites=None, anchors=None, ports=None):
    """Positions des CENTRES : {id: (x, y)}, coin haut-gauche du schéma en (0, 0).

    `ids`   : identifiants, dans l'ordre d'origine (il départage les égalités) ;
    `edges` : couples (amont, aval) ; doublons et boucles sur soi ignorés ;
    `sizes` : {id: (largeur, hauteur)} ;
    `satellites` : instruments (capteurs, afficheurs). Ceux qui sont PIQUÉS
        (`attached_satellites`) sont posés au-dessus de leur piquage, à droite
        de leur hôte, au lieu d'occuper une colonne ;
    `anchors` : {instrument: dy}, ordonnée du piquage par rapport au centre
        de l'hôte (0 par défaut : la ligne passe par le centre) ;
    `ports` : {(amont, aval): (hauteur relative de la prise de sortie, de la
        prise d'entrée)}, 0 = haut, 1 = bas : départage les liaisons d'un même
        nœud à plusieurs prises (distributeur, collecteur, té).
    """
    global _PRISES
    if ports is not None:
        precedent, _PRISES = _PRISES, dict(ports)
        try:
            return compute_layout(ids, edges, sizes, gap_x, gap_y, gap_component,
                                  satellites, anchors, None)
        finally:
            _PRISES = precedent
    ids = list(ids)
    piques = attached_satellites(ids, edges, satellites)
    if piques:
        return _avec_instruments(ids, edges, sizes, gap_x, gap_y, gap_component,
                                 piques, anchors or {})
    connus = set(ids)
    aval = {n: [] for n in ids}
    voisins = {n: [] for n in ids}
    for a, b in edges:
        if a == b or a not in connus or b not in connus:
            continue
        if b not in aval[a]:
            aval[a].append(b)
        if b not in voisins[a]:
            voisins[a].append(b)
        if a not in voisins[b]:
            voisins[b].append(a)

    relies = [n for n in ids if voisins[n]]
    isoles = [n for n in ids if not voisins[n]]
    positions, curseur_y, largeur_totale = {}, 0.0, 0.0
    for comp in _composantes(relies, voisins):
        local = _placer_composante(comp, aval, sizes, gap_x, gap_y)
        bas = max(local[n][1] + sizes[n][1] / 2.0 for n in comp)
        droite = max(local[n][0] + sizes[n][0] / 2.0 for n in comp)
        for n in comp:
            positions[n] = (local[n][0], local[n][1] + curseur_y)
        curseur_y += bas + gap_component
        largeur_totale = max(largeur_totale, droite)

    # 6. nœuds sans liaison : en ligne, dessous, dans leur ordre d'origine
    x, hauteur_ligne = 0.0, 0.0
    for n in isoles:
        w, h = sizes[n]
        if x > 0.0 and largeur_totale > 0.0 and x + w > largeur_totale:
            x, curseur_y = 0.0, curseur_y + hauteur_ligne + gap_y
            hauteur_ligne = 0.0
        positions[n] = (x + w / 2.0, curseur_y + h / 2.0)
        x += w + gap_x
        hauteur_ligne = max(hauteur_ligne, h)
    return positions


def _avec_instruments(ids, edges, sizes, gap_x, gap_y, gap_component, piques, anchors):
    """Rangement des composants, chaque hôte réservant la place de ses
    instruments piqués, puis pose des instruments au-dessus de leur piquage."""
    de_l_hote = {}
    for s in ids:                                   # ordre d'origine conservé
        if s in piques:
            de_l_hote.setdefault(piques[s], []).append(s)
    boites, reserve = dict(sizes), {}
    for hote, instruments in de_l_hote.items():
        w, h = sizes[hote]
        reserve[hote] = sum(sizes[s][0] + SAT_GAP for s in instruments)
        # au-dessus de la ligne : dégagement + instrument ; la boîte est
        # symétrique autour de la ligne (le rangement travaille sur des centres)
        haut = max(SAT_CLEAR + sizes[s][1] - anchors.get(s, 0.0) for s in instruments)
        boites[hote] = (w + reserve[hote], max(h, 2.0 * haut))
    composants = [n for n in ids if n not in piques]
    # Même pas vertical pour TOUTES les colonnes : sinon une colonne d'hôtes
    # (boîtes hautes) s'écarte plus qu'une colonne sans instrument, et les
    # lignes parallèles partent en escalier d'une colonne à l'autre.
    pas = max(boites[h][1] for h in de_l_hote)
    for n in composants:
        boites[n] = (boites[n][0], max(boites[n][1], pas))
    aretes = [(a, b) for a, b in edges if a not in piques and b not in piques]
    positions = compute_layout(composants, aretes, boites, gap_x, gap_y, gap_component)
    haut_schema = 0.0
    for hote, instruments in de_l_hote.items():
        cx, cy = positions[hote]
        w, _h = sizes[hote]
        gauche = cx - boites[hote][0] / 2.0
        positions[hote] = (gauche + w / 2.0, cy)     # l'hôte à gauche de sa boîte
        curseur = gauche + w + SAT_GAP
        for s in instruments:
            sw, sh = sizes[s]
            y = cy + anchors.get(s, 0.0) - SAT_CLEAR - sh / 2.0
            positions[s] = (curseur + sw / 2.0, y)
            curseur += sw + SAT_GAP
            haut_schema = min(haut_schema, y - sh / 2.0)
    if haut_schema < 0.0:                            # coin haut-gauche en (0, 0)
        positions = {n: (x, y - haut_schema) for n, (x, y) in positions.items()}
    return positions


# ---------------------------------------------------------------------------
# Application à une scène NodeEditor
# ---------------------------------------------------------------------------

def node_visual_rect(node):
    """Rectangle VISIBLE du nœud, dans ses propres coordonnées (x, y, w, h).

    Un nœud compact n'affiche que son symbole, bien plus petit que sa boîte :
    ranger d'après la boîte laisserait de grands vides entre les symboles."""
    gr = node.grNode
    rect = None
    lire = getattr(gr, "_symbol_visual_rect", None)
    if callable(lire):
        try:
            rect = lire()
        except Exception:
            rect = None
    if rect is None or rect.width() <= 0 or rect.height() <= 0:
        rect = gr.boundingRect()
    return (rect.x(), rect.y(), rect.width(), rect.height())


def scene_edges(scene):
    """Couples (nœud amont, nœud aval) de toutes les liaisons, signaux compris."""
    couples = []
    for edge in getattr(scene, "edges", []) or []:
        a, b = getattr(edge, "start_socket", None), getattr(edge, "end_socket", None)
        if a is None or b is None:
            continue
        if getattr(a, "is_input", False) and not getattr(b, "is_input", False):
            a, b = b, a                       # liaison tirée de l'entrée vers la sortie
        couples.append((a.node, b.node))
    return couples


def scene_edge_ports(scene):
    """{(nœud amont, nœud aval): (hauteur relative de la prise de sortie, de la
    prise d'entrée)} -- 0 = haut du symbole, 1 = bas -- pour les nœuds à
    plusieurs prises d'un même côté (distributeur, collecteur, té). None
    quand le côté n'a qu'une prise (rien à départager)."""
    def hauteur(sock):
        node = sock.node
        n_cote = sum(1 for s in (node.inputs if getattr(sock, "is_input", False) else node.outputs)
                     if getattr(s, "socket_type", None) not in (5, 7))
        if n_cote < 2:
            return None
        try:
            _px, py = node.getSocketPosition(sock.index, sock.position,
                                             sock.count_on_this_node_side)[:2]
            _x, y, _w, h = node_visual_rect(node)
            return min(1.0, max(0.0, (py - y) / h)) if h else None
        except Exception:
            return None
    prises = {}
    for edge in getattr(scene, "edges", []) or []:
        a, b = getattr(edge, "start_socket", None), getattr(edge, "end_socket", None)
        if a is None or b is None:
            continue
        if getattr(a, "is_input", False) and not getattr(b, "is_input", False):
            a, b = b, a
        prises.setdefault((a.node, b.node), (hauteur(a), hauteur(b)))
    return prises


#: Avantage qu'un symbole retourné doit apporter pour être préféré au symbole
#: à l'endroit (somme de cosinus sur ses branchements) : à égalité, on ne
#: retourne pas.
MIRROR_MARGIN = 0.1


def _orientation(node):
    return (float(getattr(node, "_rotation", 0.0) or 0.0) % 360.0,
            bool(getattr(node, "_mirror", False)))


def _centre_scene(node):
    x, y, w, h = node_visual_rect(node)
    return (node.pos.x() + x + w / 2.0, node.pos.y() + y + h / 2.0)


def _accord_des_branchements(node):
    """Somme, sur les branchements du nœud, du cosinus entre la direction de
    la prise (vue du centre du symbole) et celle du nœud relié. Vaut +1 par
    liaison quand la prise regarde son voisin, −1 quand elle lui tourne le dos."""
    x, y, w, h = node_visual_rect(node)
    cx, cy = x + w / 2.0, y + h / 2.0
    ici = _centre_scene(node)
    total = 0.0
    for sock in list(getattr(node, "inputs", [])) + list(getattr(node, "outputs", [])):
        try:
            px, py = node.getSocketPosition(sock.index, sock.position,
                                            sock.count_on_this_node_side)[:2]
        except Exception:
            continue
        vx, vy = px - cx, py - cy
        nv = (vx * vx + vy * vy) ** 0.5
        if nv == 0.0:
            continue
        for edge in list(getattr(sock, "edges", []) or []):
            autre = edge.end_socket if edge.start_socket is sock else edge.start_socket
            if autre is None or autre.node is node:
                continue
            la = _centre_scene(autre.node)
            ux, uy = la[0] - ici[0], la[1] - ici[1]
            nu = (ux * ux + uy * uy) ** 0.5
            if nu:
                total += (vx * ux + vy * uy) / (nv * nu)
    return total


def reset_orientation(node):
    """Remet le symbole à l'endroit (ni rotation ni miroir). Vrai si changé."""
    if not (hasattr(node, "set_rotation") and hasattr(node, "set_mirror")):
        return False
    rotation, miroir = _orientation(node)
    if rotation:
        node.set_rotation(0.0)
    if miroir:
        node.set_mirror(False)
    return bool(rotation or miroir)


#: Gain minimal (somme de cosinus sur les prises de fluide) pour qu'un quart
#: de tour soit préféré au symbole droit : à moins, on ne tourne pas.
ROTATION_MARGIN = 0.5


def _alignement_gauche_droite(node):
    """Somme, sur les prises de FLUIDE du nœud, de ce qui les place du bon
    côté d'un schéma lu de gauche à droite : +1 pour une entrée plein ouest ou
    une sortie plein est, −1 à l'opposé, 0 pour une prise en haut ou en bas."""
    x, y, w, h = node_visual_rect(node)
    cx, cy = x + w / 2.0, y + h / 2.0
    total = 0.0
    for prises, sens in ((getattr(node, "inputs", []), -1.0),
                         (getattr(node, "outputs", []), +1.0)):
        for sock in prises:
            if getattr(sock, "socket_type", None) in (5, 7):  # prise de signal / chaleur
                continue
            try:
                px, py = node.getSocketPosition(sock.index, sock.position,
                                                sock.count_on_this_node_side)[:2]
            except Exception:
                continue
            vx, vy = px - cx, py - cy
            norme = (vx * vx + vy * vy) ** 0.5
            if norme:
                total += sens * vx / norme
    return total


def orient_left_to_right(node):
    """Tourne le symbole par quarts de tour pour que ses entrées de fluide
    regardent à gauche et ses sorties à droite. Vrai si tourné.

    Le compresseur a ses prises en bas (aspiration) et en haut (refoulement) :
    posé droit dans un schéma lu de gauche à droite, ses liaisons font deux
    coudes. Un quart de tour le met en ligne. Un symbole déjà orienté -- ou
    qui ne gagnerait pas `ROTATION_MARGIN` -- n'est pas touché ; un composant
    à prise verticale par nature (ballon de flash) non plus."""
    if not (hasattr(node, "set_rotation") and hasattr(node, "getSocketPosition")):
        return False
    depart = float(getattr(node, "_rotation", 0.0) or 0.0)
    scores = {}
    try:
        for angle in (0.0, 90.0, 180.0, 270.0):
            node._rotation = angle
            scores[angle] = _alignement_gauche_droite(node)
    finally:
        node._rotation = depart
    meilleur = max(scores, key=lambda a: (scores[a], -a))
    if meilleur != 0.0 and scores[meilleur] > scores[0.0] + ROTATION_MARGIN:
        if meilleur == depart:
            return False                  # déjà tourné comme il faut
        node.set_rotation(meilleur)
        return True
    return False


def _signal_seul(node):
    """Bloc branché seulement en signal (régulateur, consigne, valeur) : son symbole porte
    du texte, illisible en miroir, et une ligne de signal n'a pas de sens de lecture."""
    aretes = [e for s in list(getattr(node, "inputs", [])) + list(getattr(node, "outputs", []))
              for e in (getattr(s, "edges", None) or [])]
    signaux = [getattr(getattr(e, "grEdge", None), "_is_signal_edge", None) for e in aretes]
    return bool(signaux) and all(f is not None and f() for f in signaux)


def orient_to_flow(node):
    """Retourne le symbole en miroir si ses branchements arrivent de l'autre
    côté (liaison de retour d'une boucle, fin de bande). Vrai si retourné.

    Seul le miroir horizontal est essayé : il ne change pas l'encombrement du
    symbole, donc pas le rangement. Les quarts de tour ne le sont pas -- le
    schéma rangé se lit de gauche à droite."""
    if not hasattr(node, "set_mirror") or not hasattr(node, "getSocketPosition"):
        return False
    if _signal_seul(node):
        return False
    endroit = _accord_des_branchements(node)
    node._mirror = True
    try:
        retourne = _accord_des_branchements(node)
    finally:
        node._mirror = False
    if retourne > endroit + MIRROR_MARGIN:
        node.set_mirror(True)
        return True
    return False


def _decalage_de_ligne(node, rect):
    """Écart vertical entre la LIGNE d'un composant en ligne (toutes ses
    prises de fluide à la même hauteur) et le centre de son symbole. Une
    vanne à volant a ses prises sous son centre : rangée par son centre, elle
    décalait la ligne de quelques pixels et chaque liaison faisait un coude.
    0 pour un composant dont les prises sont à des hauteurs différentes."""
    ys = []
    for sock in list(getattr(node, "inputs", [])) + list(getattr(node, "outputs", [])):
        if getattr(sock, "socket_type", None) in (5, 7):      # prise de signal / chaleur
            continue
        try:
            ys.append(node.getSocketPosition(sock.index, sock.position,
                                             sock.count_on_this_node_side)[1])
        except Exception:
            return 0.0
    if not ys or max(ys) - min(ys) > 1.0:
        return 0.0
    _x, ry, _w, h = rect
    return ys[0] - (ry + h / 2.0)


def _piquages(piques, rects):
    """{instrument: dy} : ordonnée de la prise de l'HÔTE où l'instrument est
    branché, par rapport au centre du symbole de l'hôte (un collecteur a ses
    piquages à des hauteurs différentes)."""
    dy = {}
    for instrument, hote in piques.items():
        for sock in (list(getattr(instrument, "inputs", []))
                     + list(getattr(instrument, "outputs", []))):
            for edge in list(getattr(sock, "edges", []) or []):
                autre = edge.end_socket if edge.start_socket is sock else edge.start_socket
                if autre is None or autre.node is not hote:
                    continue
                try:
                    py = hote.getSocketPosition(autre.index, autre.position,
                                                autre.count_on_this_node_side)[1]
                except Exception:
                    continue
                _x, ry, _w, h = rects[hote]
                dy[instrument] = py - (ry + h / 2.0)
    return dy


#: Couloirs : écart minimal entre deux liaisons d'un même faisceau, et marge
#: laissée entre un couloir et les prises (px). Choix d'affichage.
ROUTE_MIN_PITCH = 8.0
ROUTE_MARGIN = 10.0


def compute_routes(segments, min_pitch=ROUTE_MIN_PITCH, margin=ROUTE_MARGIN):
    """Couloir de chaque liaison coudée : {clé: abscisse}.

    `segments` : [(clé, x1, y1, x2, y2)], d'une prise à l'autre. Une liaison
    coudée se trace horizontale / verticale / horizontale ; sans couloir
    propre, toutes celles d'un faisceau (départs d'un distributeur, arrivées
    d'un collecteur) posent leur verticale à la MÊME abscisse et se
    superposent.

    Les liaisons qui partagent un même intervalle horizontal forment un
    faisceau. Dans un faisceau, l'ordre des couloirs est celui qui évite tout
    croisement entre liaisons de même sens : pour celles qui MONTENT, celle
    dont le départ est le plus haut tourne la première ; pour celles qui
    DESCENDENT, celle dont le départ est le plus bas. (Démonstration : avec
    cet ordre, la verticale de l'une n'est jamais dans la plage d'ordonnées
    d'une horizontale de l'autre.) Montantes et descendantes réutilisent les
    mêmes couloirs : leurs plages d'ordonnées sont disjointes dans un
    faisceau en éventail.

    Une liaison droite, à rebours (x2 <= x1) ou trop courte pour un couloir
    n'en reçoit pas : elle garde le tracé de l'éditeur."""
    candidates = []
    for key, x1, y1, x2, y2 in segments:
        if abs(y1 - y2) < 1.0 or x2 - x1 < 2.0 * margin + min_pitch:
            continue
        candidates.append((x1, y1, x2, y2, key))
    candidates.sort(key=lambda c: (c[0], c[2], c[1]))
    faisceaux = []                       # [gauche, droite, [liaisons]]
    for c in candidates:
        for f in faisceaux:
            gauche, droite = max(f[0], c[0]), min(f[1], c[2])
            if droite - gauche >= 2.0 * margin + min_pitch:
                f[0], f[1] = gauche, droite
                f[2].append(c)
                break
        else:
            faisceaux.append([c[0], c[2], [c]])
    routes = {}
    for gauche, droite, liaisons in faisceaux:
        montantes = sorted((c for c in liaisons if c[3] < c[1]), key=lambda c: c[1])
        descendantes = sorted((c for c in liaisons if c[3] > c[1]), key=lambda c: -c[1])
        n = max(len(montantes), len(descendantes))
        pas = (droite - gauche - 2.0 * margin) / (n + 1)
        for groupe in (montantes, descendantes):
            for k, c in enumerate(groupe):
                routes[c[4]] = gauche + margin + (k + 1) * pas
    return routes


def route_edges(scene, skip=()):
    """Pose (ou retire) le couloir `route_fraction` des liaisons orthogonales
    de la scène, d'après `compute_routes`. `skip` : {instrument piqué: hôte} ;
    leurs liaisons gardent le tracé simple, et le couloir d'une liaison qui
    quitte un hôte commence APRÈS ses instruments (il ne les traverse pas).
    Rend le nombre de couloirs."""
    segments, par_cle = [], {}
    degage = {}                          # hôte -> abscisse à droite de ses instruments
    for instrument, hote in dict(skip).items() if isinstance(skip, dict) else ():
        x, _y, w, _h = node_visual_rect(instrument)
        degage[hote] = max(degage.get(hote, float("-inf")), instrument.pos.x() + x + w)
    for edge in list(getattr(scene, "edges", []) or []):
        if hasattr(edge, "route_fraction"):
            edge.route_fraction = None
        a, b = getattr(edge, "start_socket", None), getattr(edge, "end_socket", None)
        gr = getattr(edge, "grEdge", None)
        if a is None or b is None or gr is None or not hasattr(edge, "route_fraction"):
            continue
        if getattr(edge, "edge_type", None) != 3 or a.node in skip or b.node in skip:
            continue
        try:
            (sx, sy), (dx, dy) = gr.posSource[:2], gr.posDestination[:2]
        except Exception:
            continue
        cle = id(edge)
        par_cle[cle] = (edge, sx, dx)
        if sx <= dx:
            gauche = max(sx, degage.get(a.node, sx))
            segments.append((cle, gauche, sy, dx, dy))
        else:
            gauche = max(dx, degage.get(b.node, dx))
            segments.append((cle, gauche, dy, sx, sy))
    poses = 0
    for cle, x in compute_routes(segments).items():
        edge, sx, dx = par_cle[cle]
        edge.route_fraction = (x - sx) / (dx - sx)
        poses += 1
    return poses


def _segments(points):
    return [(points[i], points[i + 1]) for i in range(len(points) - 1)]


def _superposes(points, poses, ecart=4.0):
    """Le tracé longe-t-il, au même endroit, une liaison déjà posée ?"""
    for a, b in _segments(points):
        k = 1 if abs(a[1] - b[1]) < 1e-6 else 0      # 1 : segment horizontal
        for c, d in poses:
            if abs(c[k] - d[k]) > 1e-6 or abs(a[k] - c[k]) > ecart:
                continue
            j = 1 - k
            if (min(max(a[j], b[j]), max(c[j], d[j]))
                    - max(min(a[j], b[j]), min(c[j], d[j]))) > 2.0:
                return True
    return False


def edge_points(edge):
    """Points du tracé affiché d'une liaison à angles droits."""
    path = edge.grEdge.calcPath()
    return [(path.elementAt(i).x, path.elementAt(i).y) for i in range(path.elementCount())]


def refine_mirrors(nodes):
    """Retourne en miroir un symbole quand ses liaisons y gagnent plus d'un coude
    (échangeur à quatre prises, sens de lecture inversé). `orient_to_flow` ne regarde que
    la direction des voisins ; ici on compare les tracés eux-mêmes. Rend le nombre de
    symboles retournés."""
    from NodeEditor.nodeeditor.orthogonal_route import (BEND_COST, outward, route_cost,
                                                        simple_route)

    def cout(node):
        """(coût des liaisons du nœud, plus grand nombre de coudes)"""
        total, coudes = 0.0, 0
        for sock in list(node.inputs) + list(node.outputs):
            for edge in sock.edges:
                a, b = edge.start_socket, edge.end_socket
                if a is None or b is None or a.node is b.node or edge.edge_type != 3:
                    continue
                if edge.grEdge._is_signal_edge():
                    continue
                edge.updatePositions()
                p, q = tuple(edge.grEdge.posSource), tuple(edge.grEdge.posDestination)
                calc = edge.grEdge.pathCalculator
                ra, rb = calc.symbol_rect(a), calc.symbol_rect(b)
                points = simple_route(p, outward(p, ra, a.is_output), q,
                                      outward(q, rb, b.is_output), ra, rb)
                total += route_cost(points, (ra, rb))
                coudes = max(coudes, len(points) - 2)
        return total, coudes

    changes = 0
    for _passe in range(3):
        encore = False
        for node in nodes:
            if not hasattr(node, "set_mirror") or _signal_seul(node):
                continue
            (avant, coudes), miroir = cout(node), _orientation(node)[1]
            if coudes < 3:                           # rien à gagner : au plus un palier
                continue
            node.set_mirror(not miroir)
            if cout(node)[0] < avant - BEND_COST:
                encore, changes = True, changes + 1
            else:
                node.set_mirror(miroir)
        if not encore:
            break
    return changes


def contour_edges(scene):
    """Fait contourner les symboles aux liaisons orthogonales de la scène.

    Une liaison qui ne traverse rien et n'en recouvre aucune autre garde son
    tracé ; sinon `orthogonal_route.find_route` en cherche un, enregistré dans
    `edge.route`. Rend le nombre de liaisons détournées."""
    from NodeEditor.nodeeditor.orthogonal_route import (crosses, find_route, hits,
                                                        leaves_well, outward)
    rects = {}
    for n in scene.nodes:
        x, y, w, h = node_visual_rect(n)
        rects[n] = (n.pos.x() + x, n.pos.y() + y, w, h)
    aretes = []
    for edge in scene.edges:
        a, b = edge.start_socket, edge.end_socket
        if a is None or b is None or a.node is b.node:
            continue
        if edge.grEdge._is_signal_edge():
            continue
        if edge.edge_type == 3:
            edge.route = None
            p, q = edge.grEdge.posSource, edge.grEdge.posDestination
            aretes.append((abs(p[0] - q[0]) + abs(p[1] - q[1]), len(aretes), edge))
    poses, detours = [], 0                 # [(segment, prise de départ, prise d'arrivée)]
    for _l, _i, edge in sorted(aretes, key=lambda t: t[:2]):
        a, b = edge.start_socket, edge.end_socket
        points = edge_points(edge)
        # deux liaisons d'une même prise ont le droit de partir ensemble
        autres_lignes = [s for s, x, y in poses if x not in (a, b) and y not in (a, b)]
        calc = edge.grEdge.pathCalculator
        ra, rb = calc.symbol_rect(a), calc.symbol_rect(b)
        obstacles = [r for n, r in rects.items() if n is not a.node and n is not b.node]
        p, q = points[0], points[-1]
        u, v = outward(p, ra, a.is_output), outward(q, rb, b.is_output)
        if (not leaves_well(points, u, v) or hits(points, obstacles, (ra, rb))
                or _superposes(points, autres_lignes)):
            args = (p, u, q, v, ra, rb)
            nouveau = None
            for marge in (60.0, 200.0, 600.0):     # d'abord avec les seuls voisins
                zone = (min(p[0], q[0]) - marge, min(p[1], q[1]) - marge,
                        abs(p[0] - q[0]) + 2 * marge, abs(p[1] - q[1]) + 2 * marge)
                proches = [r for r in obstacles
                           if crosses((r[0], r[1]), (r[0] + r[2], r[1] + r[3]), zone)]
                nouveau = find_route(*args, others=proches,
                                     laid=[s for s in autres_lignes if crosses(*s, zone)])
                if nouveau and not hits(nouveau, obstacles):
                    break
            if nouveau:
                edge.route = nouveau
                points, detours = nouveau, detours + 1
        poses += [(s, a, b) for s in _segments(points)]
    return detours


def arrange_scene(scene, gap_x=GAP_X, gap_y=GAP_Y):
    """Range les nœuds de la scène et les oriente dans le sens du fluide.
    Rend le nombre de nœuds déplacés ou réorientés.

    Le coin haut-gauche du schéma reste où il était : le schéma est rangé sur
    place, il ne saute pas ailleurs dans la scène.

    Orientation : le schéma rangé se lit de gauche à droite. Chaque symbole
    est d'abord remis à l'endroit, puis tourné par quarts de tour si ses prises
    sont en haut et en bas (`orient_left_to_right` : le compresseur) ; une
    fois les positions fixées, un symbole dont les branchements arrivent de
    l'autre côté est retourné en miroir (`orient_to_flow`)."""
    noeuds = list(getattr(scene, "nodes", []) or [])
    if not noeuds:
        return 0
    orientation_avant = {n: _orientation(n) for n in noeuds}
    aretes = scene_edges(scene)
    # Instruments piqués (capteur, afficheur) : `LAYOUT_SATELLITE` sur la classe
    # du nœud. Ils restent DROITS -- leur prise regarde la ligne, en dessous.
    piques = attached_satellites(
        noeuds, aretes, [n for n in noeuds if getattr(n, "LAYOUT_SATELLITE", False)])
    from PyqtSimulator.scene_cycle_frigo import cycles, ranger_cycles
    frigo = cycles(scene, piques)
    if frigo:
        return _arranger_avec_cycles(scene, noeuds, aretes, piques, frigo, ranger_cycles,
                                     orientation_avant, gap_x, gap_y)
    for n in noeuds:
        reset_orientation(n)
        if n not in piques:
            orient_left_to_right(n)
    rects = {n: node_visual_rect(n) for n in noeuds}
    tailles = {n: (rects[n][2], rects[n][3]) for n in noeuds}
    positions = compute_layout(noeuds, aretes, tailles, gap_x, gap_y,
                               satellites=list(piques),
                               anchors=_piquages(piques, rects),
                               ports=scene_edge_ports(scene))

    gauche = min(n.pos.x() + rects[n][0] for n in noeuds)
    haut = min(n.pos.y() + rects[n][1] for n in noeuds)
    # la LIGNE d'un composant passe par ses prises, pas par son centre ; un
    # instrument piqué suit son hôte
    ligne = {n: _decalage_de_ligne(n, rects[n]) for n in noeuds if n not in piques}
    for instrument, hote in piques.items():
        ligne[instrument] = ligne[hote]
    deplaces = 0
    cibles = {}
    for n in noeuds:
        rx, ry, w, h = rects[n]
        cx, cy = positions[n]
        cibles[n] = (cx - w / 2.0 - rx, cy - h / 2.0 - ry - ligne[n])
    _decaler_coudes(noeuds, cibles, rects, piques)
    # Recalage sur le coin haut-gauche d'AVANT, mesuré sur les positions
    # d'arrivée : le décalage de ligne (et un instrument posé au-dessus)
    # déplace le haut du schéma ; sans ce recalage chaque clic faisait glisser
    # tout le schéma (7,75 px par clic mesurés sur un réseau à 8 circuits).
    dx = gauche - min(cibles[n][0] + rects[n][0] for n in noeuds)
    dy = haut - min(cibles[n][1] + rects[n][1] for n in noeuds)
    for n in noeuds:
        x, y = cibles[n][0] + dx, cibles[n][1] + dy
        bouge = abs(x - n.pos.x()) > 0.5 or abs(y - n.pos.y()) > 0.5
        n.setPos(x, y)
        rects[n] = bouge
    for n in noeuds:
        if n not in piques:
            orient_to_flow(n)
    if all(hasattr(getattr(e.grEdge, "pathCalculator", None), "symbol_rect")
           for e in getattr(scene, "edges", []) if getattr(e, "edge_type", None) == 3):
        refine_mirrors([n for n in noeuds if n not in piques])
    for n in noeuds:
        if rects[n] or _orientation(n) != orientation_avant[n]:
            deplaces += 1
        n.updateConnectedEdges()
    # couloirs des liaisons, une fois les prises à leur place définitive
    avant = [getattr(e, "route_fraction", None) for e in getattr(scene, "edges", [])]
    traces_avant = [getattr(e, "route", None) for e in getattr(scene, "edges", [])]
    route_edges(scene, skip=piques)
    if all(hasattr(e, "route") for e in getattr(scene, "edges", [])):
        contour_edges(scene)
    traces = [getattr(e, "route", None) for e in getattr(scene, "edges", [])]
    apres = [getattr(e, "route_fraction", None) for e in getattr(scene, "edges", [])]
    for n in noeuds:
        n.updateConnectedEdges()
    if not deplaces and traces != traces_avant:
        deplaces = 1
    if not deplaces and any(
            (x is None) != (y is None) or (x is not None and abs(x - y) > 1e-6)
            for x, y in zip(avant, apres)):
        deplaces = 1                     # seuls des tracés ont changé : à annuler aussi
    return deplaces


def _arranger_avec_cycles(scene, noeuds, aretes, piques, frigo, ranger_cycles,
                          orientation_avant, gap_x, gap_y):
    """Scène à cycles frigorifiques : chaque cycle dans sa disposition d'usage
    (`scene_cycle_frigo`), le reste du schéma rangé dessous comme d'habitude."""
    avant = {n: (n.pos.x(), n.pos.y()) for n in noeuds}
    rects = {n: node_visual_rect(n) for n in noeuds}
    gauche = min(n.pos.x() + rects[n][0] for n in noeuds)
    haut = min(n.pos.y() + rects[n][1] for n in noeuds)
    traces = [getattr(e, "route", None) for e in scene.edges]
    for s in piques:
        reset_orientation(s)
    _l, bas = ranger_cycles(scene, frigo, piques)
    places = {n for comp, _liens in frigo for n in comp}
    places |= {s for s, h in piques.items() if h in places}
    reste = [n for n in noeuds if n not in places]
    if reste:
        for n in reste:
            reset_orientation(n)
            if n not in piques:
                orient_left_to_right(n)
        rects = {n: node_visual_rect(n) for n in reste}
        liens = [(a, b) for a, b in aretes if a in rects and b in rects]
        siens = {s: h for s, h in piques.items() if s in rects}
        pos = compute_layout(reste, liens, {n: rects[n][2:] for n in reste}, gap_x, gap_y,
                             satellites=list(siens), anchors=_piquages(siens, rects),
                             ports=scene_edge_ports(scene))
        for n in reste:
            x, y, w, h = rects[n]
            n.setPos(pos[n][0] - w / 2.0 - x, bas + GAP_COMPONENT + pos[n][1] - h / 2.0 - y)
        for n in reste:
            if n not in piques:
                orient_to_flow(n)
    rects = {n: node_visual_rect(n) for n in noeuds}
    dx = gauche - min(n.pos.x() + rects[n][0] for n in noeuds)
    dy = haut - min(n.pos.y() + rects[n][1] for n in noeuds)
    for n in noeuds:
        n.setPos(n.pos.x() + dx, n.pos.y() + dy)
    for e in scene.edges:
        if hasattr(e, "route_fraction"):
            e.route_fraction = None
    for n in noeuds:
        n.updateConnectedEdges()
    if all(hasattr(e, "route") for e in scene.edges):
        contour_edges(scene)
    for n in noeuds:
        n.updateConnectedEdges()
    change = sum(abs(n.pos.x() - avant[n][0]) > 0.5 or abs(n.pos.y() - avant[n][1]) > 0.5
                 or _orientation(n) != orientation_avant[n] for n in noeuds)
    return change or int(traces != [getattr(e, "route", None) for e in scene.edges])


def _decaler_coudes(noeuds, cibles, rects, piques, decalage=None):
    """Décale chaque coude (`LAYOUT_BEND` sur sa classe) de `BEND_SHIFT` hors
    de la ligne : ses liaisons d'entrée et de sortie font alors un angle.

    Le sens alterne d'un coude au suivant (ordre de lecture), pour qu'une
    suite de coudes dessine une ligne brisée sans dériver ; s'il ferait
    chevaucher un autre nœud, l'autre sens est essayé, sinon le coude reste
    sur la ligne. Les instruments piqués sur le coude le suivent.
    Déterministe : ranger deux fois donne les mêmes positions."""
    d = BEND_SHIFT if decalage is None else float(decalage)
    coudes = [n for n in noeuds
              if getattr(n, "LAYOUT_BEND", False) and n not in piques]
    if not coudes or d <= 0.0:
        return 0
    portes = {}
    for instrument, hote in piques.items():
        portes.setdefault(hote, []).append(instrument)

    def boite(n, dy=0.0):
        rx, ry, w, h = rects[n]
        x, y = cibles[n]
        return (x + rx, y + ry + dy, x + rx + w, y + ry + h + dy)

    def chevauche(a, b):
        return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]

    coudes.sort(key=lambda n: (round(cibles[n][1], 1), cibles[n][0]))
    decales = 0
    for i, n in enumerate(coudes):
        groupe = [n] + portes.get(n, [])
        autres = [m for m in noeuds if m not in groupe]
        for sens in ((1.0, -1.0) if i % 2 == 0 else (-1.0, 1.0)):
            dy = sens * d
            if not any(chevauche(boite(g, dy), boite(m)) for g in groupe for m in autres):
                for g in groupe:
                    cibles[g] = (cibles[g][0], cibles[g][1] + dy)
                decales += 1
                break
    return decales


def scene_visual_bounds(scene):
    """(gauche, haut, droite, bas) de ce qui est visible des nœuds, ou None."""
    noeuds = list(getattr(scene, "nodes", []) or [])
    if not noeuds:
        return None
    rects = {n: node_visual_rect(n) for n in noeuds}
    return (min(n.pos.x() + rects[n][0] for n in noeuds),
            min(n.pos.y() + rects[n][1] for n in noeuds),
            max(n.pos.x() + rects[n][0] + rects[n][2] for n in noeuds),
            max(n.pos.y() + rects[n][1] + rects[n][3] for n in noeuds))
