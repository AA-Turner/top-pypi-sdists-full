# -*- coding: utf-8 -*-
"""Analyse d'une scène AVANT le calcul (2026-11-09, « un seul bouton Simuler »).

Ce que font les simulateurs commerciaux avant de lancer un calcul : HYSYS
signale les objets sous-spécifiés, Aspen Plus découpe le schéma et repère les
boucles à couper. Ici, trois constats, tous MESURÉS sur la topologie, aucun ne
bloque le calcul — ils l'expliquent :

* entrée de fluide non reliée : le nœud ne pourra pas être calculé ;
* boucle fermée sans nœud « Bouclage » : le moteur historique, qui tire le
  calcul depuis les nœuds terminaux, ne sait pas où l'entamer ;
* aucun nœud terminal (Sortie, Capteur, ...) : le moteur historique n'évaluera
  RIEN. Le cas qui l'a motivé : l'exemple « Absorption à simple effet »
  finissait sans aucune valeur, sans nœud invalide, et annonçait seulement
  « convergence non mesurée ».
  Depuis le 10/11/2026, une chaîne OUVERTE sans nœud Sortie est calculée
  quand même, depuis ses EXTRÉMITÉS LIBRES (`free_ends`) : Source ->
  Compresseur -> Chambre -> Turbine (Brayton de Moran, Ex. 9.3) ne calculait
  rien et s'affichait « converged ». Le constat ne vaut donc plus que pour une
  scène qui n'a ni terminal, ni Bouclage, ni extrémité libre.

Le module ne dépend que des attributs de la scène NodeEditor (nœuds, sockets,
liaisons) : il s'utilise sans fenêtre.
"""

SIGNAL_SOCKET_TYPE = 5
HEAT_SOCKET_TYPE = 7          # port de chaleur : réseau thermique, hors graphe de fluide
TERMINAL_CLASSES = ("CalcNode_Output", "CalcNode_Sensor", "CalcNode_AirSensor")


def _titre(node):
    return getattr(node, "title", None) or getattr(node, "op_title", None) or "?"


def _fluid_sockets(sockets):
    return [s for s in (sockets or [])
            if getattr(s, "socket_type", None) not in (SIGNAL_SOCKET_TYPE, HEAT_SOCKET_TYPE)]


def _is_flow_node(node):
    return bool(_fluid_sockets(getattr(node, "inputs", None))
                or _fluid_sockets(getattr(node, "outputs", None)))


def entree_facultative(node, index):
    """Le nœud sait se calculer sans cette entrée (`OPTIONAL_INPUT_INDICES`), ex. les
    retours de condensats d'un dégazeur (22/12/2026)."""
    return index in getattr(node, "OPTIONAL_INPUT_INDICES", ())


def is_terminal(node):
    return (type(node).__name__ in TERMINAL_CLASSES
            or bool(getattr(node, "TERMINAL_EVAL", False)))


def fluid_graph(scene):
    """{nœud: [nœuds aval]} par les seules liaisons de fluide."""
    graphe = {n: [] for n in scene.nodes}
    for n in scene.nodes:
        for sock in _fluid_sockets(getattr(n, "outputs", None)):
            for edge in list(getattr(sock, "edges", []) or []):
                autre = edge.end_socket if edge.start_socket is sock else edge.start_socket
                if autre is None or getattr(autre, "socket_type", None) in (SIGNAL_SOCKET_TYPE,
                                                                             HEAT_SOCKET_TYPE):
                    continue
                aval = getattr(autre, "node", None)
                if aval in graphe and aval not in graphe[n]:
                    graphe[n].append(aval)
    return graphe


def strongly_connected_components(graphe):
    """Tarjan, itératif (pas de récursion profonde sur une grande scène)."""
    index, lowlink, sur_pile, pile, sortie = {}, {}, set(), [], []
    compteur = [0]
    for racine in graphe:
        if racine in index:
            continue
        travail = [(racine, iter(graphe[racine]))]
        index[racine] = lowlink[racine] = compteur[0]
        compteur[0] += 1
        pile.append(racine)
        sur_pile.add(racine)
        while travail:
            v, enfants = travail[-1]
            avance = False
            for w in enfants:
                if w not in index:
                    index[w] = lowlink[w] = compteur[0]
                    compteur[0] += 1
                    pile.append(w)
                    sur_pile.add(w)
                    travail.append((w, iter(graphe[w])))
                    avance = True
                    break
                if w in sur_pile:
                    lowlink[v] = min(lowlink[v], index[w])
            if avance:
                continue
            travail.pop()
            if travail:
                parent = travail[-1][0]
                lowlink[parent] = min(lowlink[parent], lowlink[v])
            if lowlink[v] == index[v]:
                composante = []
                while True:
                    w = pile.pop()
                    sur_pile.discard(w)
                    composante.append(w)
                    if w is v:
                        break
                sortie.append(composante)
    return sortie


def connected_components(graphe):
    """Composantes connexes (non orientées) du graphe de fluide."""
    voisins = {n: set(v) for n, v in graphe.items()}
    for n, avals in graphe.items():
        for a in avals:
            voisins[a].add(n)
    vus, sortie = set(), []
    for n in graphe:
        if n in vus:
            continue
        composante, file = [], [n]
        vus.add(n)
        while file:
            x = file.pop()
            composante.append(x)
            for y in voisins[x]:
                if y not in vus:
                    vus.add(y)
                    file.append(y)
        sortie.append(composante)
    return sortie


def is_recycle_tear(node, recycle_op_code=None):
    """Nœud de coupure d'une boucle fermée : « Bouclage », « Bouclage solution »
    (attribut de classe `TEAR_INDICES`), ou l'op_code passé explicitement."""
    if recycle_op_code is not None and getattr(node, "op_code", None) == recycle_op_code:
        return True
    return getattr(type(node), "TEAR_INDICES", None) is not None


def free_ends(scene, recycle_op_code=None):
    """Extrémités libres : composants de procédé dont AUCUNE sortie de fluide
    n'est reliée, et dont toutes les entrées de fluide le sont.

    Le moteur historique tire le calcul depuis l'aval. Un tel nœud est donc un
    point de départ aussi légitime qu'un nœud Sortie : rien ne le remonterait
    sinon. Sont exclus : les terminaux et les Bouclages (déjà points de
    départ), une source isolée (pas d'entrée : rien à remonter), et un nœud
    dont une entrée n'est pas reliée (il ne peut pas être calculé, l'analyse le
    signale déjà -- le forcer le rendrait invalide sans rien apprendre)."""
    libres = []
    for n in scene.nodes:
        if is_terminal(n) or is_recycle_tear(n, recycle_op_code):
            continue
        entrees = _fluid_sockets(getattr(n, "inputs", None))
        sorties = _fluid_sockets(getattr(n, "outputs", None))
        if not entrees or not sorties:
            continue
        if any(not (getattr(s, "edges", None) or []) and not entree_facultative(n, i)
               for i, s in enumerate(entrees)):
            continue
        if any((getattr(s, "edges", None) or []) for s in sorties):
            continue
        libres.append(n)
    return libres


def isolated_sources(scene, recycle_op_code=None):
    """Nœuds de procédé sans entrée de fluide et dont aucune sortie n'est reliée
    (source seule, foyer...). Ils ne sont pas des points de départ de la scène,
    mais leurs résultats doivent suivre leurs saisies (VB163)."""
    return [n for n in scene.nodes
            if hasattr(n, "evalImplementation")
            and not is_terminal(n) and not is_recycle_tear(n, recycle_op_code)
            and not getattr(n, "OBSERVER_EVAL", False)
            and not _fluid_sockets(getattr(n, "inputs", None))
            and _fluid_sockets(getattr(n, "outputs", None))
            and not any((getattr(s, "edges", None) or [])
                        for s in _fluid_sockets(getattr(n, "outputs", None)))]


def analyze_scene(scene, recycle_op_code=None, engine="legacy_callback"):
    """Constats de topologie : dict de listes, plus `messages` (texte).

    Les constats « boucle sans Bouclage » et « aucun nœud terminal » ne
    concernent que le moteur historique (`engine="legacy_callback"`) : le
    solveur nodal résout les boucles et n'a pas besoin de point de départ."""
    graphe = fluid_graph(scene)
    non_relies = []
    for n in scene.nodes:
        # Un afficheur ou un capteur peut etre alimente par un lien de SIGNAL
        # plutot que par une liaison : seul un composant de procede (qui rend
        # un courant de fluide) a besoin de toutes ses entrees.
        if not _fluid_sockets(getattr(n, "outputs", None)):
            continue
        if getattr(n, "FLUID_INPUTS_OPTIONAL", False):
            continue                    # ex. volume de bâtiment sans CTA
        for i, sock in enumerate(getattr(n, "inputs", None) or []):
            if getattr(sock, "socket_type", None) == SIGNAL_SOCKET_TYPE:
                continue
            if not (getattr(sock, "edges", None) or []) and not entree_facultative(n, i):
                non_relies.append((n, i))

    boucles = []
    historique = engine == "legacy_callback"
    # Un nœud Bouclage ne remonte PAS son entrée : la liaison qui y entre ne
    # transmet rien au calcul. On la retire AVANT de chercher les boucles, et
    # toute boucle restante est une boucle que rien ne coupe. (Avant le
    # 10/11/2026, une boucle CONTENANT un Bouclage était réputée coupée :
    # échangeur de solution <-> générateur, imbriquée dans la boucle de
    # solution coupée ailleurs, passait inaperçue et la remontée tournait sans
    # fin.)
    coupe = {n: [v for v in aval if not is_recycle_tear(v, recycle_op_code)]
             for n, aval in graphe.items()}
    for comp in (strongly_connected_components(coupe) if historique else []):
        boucle = len(comp) > 1 or (comp and comp[0] in coupe.get(comp[0], []))
        if not boucle:
            continue
        boucles.append(comp)

    flux = [n for n in scene.nodes if _is_flow_node(n)]
    # Points de depart du moteur historique : les terminaux, et les noeuds
    # « Bouclage », d'ou `_solveRecycles` tire le calcul de la boucle.
    terminaux = [n for n in scene.nodes
                 if is_terminal(n) or is_recycle_tear(n, recycle_op_code)]

    messages = []
    for n, i in non_relies:
        messages.append("« %s » : entrée de fluide n°%d non reliée." % (_titre(n), i + 1))
    for comp in boucles:
        noms = ", ".join(sorted(_titre(n) for n in comp)[:6])
        messages.append("Boucle fermée sans nœud « Bouclage » (%s) : ajouter un nœud "
                        "Bouclage pour indiquer où l'entamer." % noms)
    libres = free_ends(scene, recycle_op_code)
    # Des valeurs existent déjà : les nœuds autonomes (volume de bâtiment...) ont
    # tiré le calcul, le constat serait faux (10/12/2026).
    if (historique and flux and not terminaux and not libres
            and all(getattr(n, "value", None) is None for n in flux)):
        messages.append("Aucun nœud terminal (Sortie, Capteur...) : le moteur historique "
                        "n'a aucun point de départ et ne calculera rien.")
    return {
        "unconnected_inputs": non_relies,
        "loops_without_recycle": boucles,
        "terminal_nodes": terminaux,
        "free_ends": libres,
        "flow_nodes": flux,
        "messages": messages,
    }
