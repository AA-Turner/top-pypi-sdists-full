# -*- coding: utf-8 -*-
"""``Schema`` -> nœuds et liaisons d'une scène PyqtSimulator.

Règles :

* un débit n'est jamais dupliqué : une sortie qui alimente plusieurs équipements passe
  par un Diviseur, plusieurs arrivées sur une seule entrée par un Mélangeur ;
* une boucle fermée reçoit un nœud Bouclage, sans lequel le moteur ne la calcule pas ;
* une valeur lue va dans le champ prévu par le catalogue ; sinon elle est signalée ;
* tout défaut qui compte (fluide, débit, température, pression d'une source) est signalé.
"""
from PyqtSimulator.schema_import.catalogue import BOUCLAGE, type_de
from PyqtSimulator.schema_import.modele import Equipement, Liaison, Schema

#: Écart visé entre deux nœuds voisins (unités de scène) : choix d'affichage.
PAS = 190.0
#: Écart maximal entre deux rangées voisines, en part de PAS.
ECART_MAX = 1.3
FLUIDE_SUPPOSE = "water"
_GRANDEURS = {"temperature": "température", "pression": "pression", "debit": "débit",
              "puissance": "puissance", "rendement": "rendement", "humidite": "humidité"}


def _nom(e):
    return "« %s »" % (e.nom or type_de(e.type).libelle)


def preparer(schema):
    """Copie du schéma prête à construire : jonctions, bouclages et sources ajoutés."""
    s = Schema(schema.largeur, schema.hauteur, fluide=schema.fluide, avertissements=list(schema.avertissements))
    for e in schema.equipements:
        if e.type is None:
            s.avertir("Non identifié, ignoré : %s." % (e.nom or e.id))
        else:
            s.equipements.append(Equipement(e.id, e.type, e.nom, e.boite, list(e.valeurs), e.fluide))
    connus = s.par_id()
    for l in schema.liaisons:
        if l.de in connus and l.vers in connus and l.de != l.vers:
            s.liaisons.append(Liaison(l.de, l.vers, l.sens_lu, l.cote, l.point_de, l.point_vers))
    _domaines(s)
    _jonctions(s)
    _capacites(s)
    _bouclages(s)
    return s


def _ajouter(s, type_, x, y, prefixe):
    k = 1
    pris = s.par_id()
    while "%s%d" % (prefixe, k) in pris:
        k += 1
    e = Equipement("%s%d" % (prefixe, k), type_, "", (x - 1, y - 1, x + 1, y + 1))
    s.equipements.append(e)
    return e


def _entrees(s, i):
    return [l for l in s.liaisons if l.vers == i]


def _sorties(s, i):
    return [l for l in s.liaisons if l.de == i]


def _domaines(s):
    """Ligne d'air humide : ses sources et sorties sont celles des nœuds CTA."""
    eq = s.par_id()
    air = {e.id for e in s.equipements if type_de(e.type).domaine == "air"}
    # un équipement à deux courants (batterie à eau) ne transmet pas le domaine
    pile, vus = [i for i in air if len(_entrees(s, i)) < 2 or eq[i].type != "batterie_chaude"], set()
    while pile:
        i = pile.pop()
        if i in vus:
            continue
        vus.add(i)
        for j in [l.vers for l in _sorties(s, i)] + [l.de for l in _entrees(s, i)]:
            if j in vus:
                continue
            e = eq[j]
            remplace = {"source": "source_air", "sortie": "sortie_air", "melangeur": "melangeur_air"}
            if e.type in remplace:
                e.type = remplace[e.type]
                pile.append(j)
            elif type_de(e.type).domaine == "gaine":
                ent, sor = _entrees(s, j), _sorties(s, j)
                if len(ent) == 1 and len(sor) == 1:
                    s.liaisons = [l for l in s.liaisons if l not in (ent[0], sor[0])]
                    s.liaisons.append(Liaison(ent[0].de, sor[0].vers, ent[0].sens_lu and sor[0].sens_lu,
                                              sor[0].cote, ent[0].point_de, sor[0].point_vers))
                    s.equipements.remove(e)
                    vus.discard(i)
                    pile.append(i)
                    s.avertir("%s non modélisé : ce nœud n'a pas de port d'air humide ; "
                              "la ligne d'air passe directement." % _nom(e))
                    break
            elif type_de(e.type).domaine == "air":
                pile.append(j)
            elif e.type == "diviseur":
                s.avertir("Partage d'une ligne d'air humide : aucun nœud ne le fait ; à reprendre à la main.")
            else:
                s.avertir("%s est sur une ligne d'air humide mais attend un port de fluide : "
                          "liaison à vérifier." % _nom(e))


def _jonctions(s):
    """Un seul raccord par prise : diviseurs et mélangeurs ajoutés, en chaîne s'il le faut."""
    for e in list(s.equipements):
        no = max(v[2] for v in type_de(e.type).variantes)
        ni = max(v[1] for v in type_de(e.type).variantes)
        x, y = e.centre
        dec = 0.35 * max(e.boite[2] - e.boite[0], 40.0) + 30.0
        air = type_de(e.type).domaine == "air"
        sor = _sorties(s, e.id)
        if len(sor) > no and (no == 1 or e.type == "diviseur") and not air:
            amont, reste = e.id, sor
            if e.type == "diviseur":
                reste = sor[1:]
            while len(reste) > 1:
                d = _ajouter(s, "diviseur", x + dec, y, "d")
                s.liaisons.append(Liaison(amont, d.id, reste[0].sens_lu, point_de=reste[0].point_de))
                reste[0].de = d.id
                reste[0].point_de = None
                amont, reste, x = d.id, reste[1:], x + dec
            reste[0].de, reste[0].point_de = amont, None
        ent = _entrees(s, e.id)
        if len(ent) > ni and (ni == 1 or type_de(e.type).cle in ("melangeur", "melangeur_air")):
            x, y = e.centre
            aval, reste = e.id, ent
            if ni == 2:
                reste = ent[1:]
            while len(reste) > 1:
                m = _ajouter(s, "melangeur_air" if air else "melangeur", x - dec, y, "m")
                s.liaisons.append(Liaison(m.id, aval, reste[0].sens_lu, point_vers=reste[0].point_vers))
                reste[0].vers = m.id
                reste[0].point_vers = None
                aval, reste, x = m.id, reste[1:], x - dec
            reste[0].vers, reste[0].point_vers = aval, None


def variante(schema, e):
    """Nœud retenu : le plus petit qui accepte les raccords dessinés, sinon le plus grand."""
    ni, no = len(_entrees(schema, e.id)), len(_sorties(schema, e.id))
    vs = type_de(e.type).variantes
    for v in sorted(vs, key=lambda v: v[1] + v[2]):
        if v[1] >= ni and v[2] >= no:
            return v
    return max(vs, key=lambda v: v[1] + v[2])


def _capacites(s):
    for e in s.equipements:
        _, ni, no = variante(s, e)
        for liste, n, mot in ((_entrees(s, e.id), ni, "entrée"), (_sorties(s, e.id), no, "sortie")):
            for l in liste[n:]:
                s.liaisons.remove(l)
                autre = s.par_id()[l.de if mot == "entrée" else l.vers]
                s.avertir("%s : le nœud n'a que %d %s(s) ; liaison avec %s non créée."
                          % (_nom(e), n, mot, _nom(autre)))


def _bouclages(s):
    import networkx as nx
    while True:
        # un Bouclage coupe la boucle : ses liaisons aval ne comptent plus
        coupes = {e.id for e in s.equipements if e.type == BOUCLAGE.cle}
        g = nx.DiGraph([(l.de, l.vers) for l in s.liaisons if l.de not in coupes])
        boucle = next((c for c in nx.strongly_connected_components(g) if len(c) > 1), None)
        if boucle is None:
            return
        eq = s.par_id()
        internes = [l for l in s.liaisons if l.de in boucle and l.vers in boucle and l.de not in coupes]
        if any(type_de(eq[i].type).domaine == "air" for i in boucle):
            s.avertir("Recyclage d'air humide : le nœud Bouclage ne prend pas l'air humide ; "
                      "boucle à ouvrir à la main.")
            return
        # avant une machine, l'état du fluide se devine le mieux (aspiration)
        machines = ("compresseur", "compresseur_vis", "compresseur_pistons", "pompe")
        l = min(internes, key=lambda l: machines.index(eq[l.vers].type) if eq[l.vers].type in machines else 9)
        (xa, ya), (xb, yb) = eq[l.de].centre, eq[l.vers].centre
        b = _ajouter(s, BOUCLAGE.cle, (xa + xb) / 2.0, (ya + yb) / 2.0, "b")
        s.liaisons.append(Liaison(b.id, l.vers, l.sens_lu, l.cote, None, l.point_vers))
        l.vers, l.point_vers, l.cote = b.id, None, None
        s.avertir("Boucle fermée : nœud Bouclage ajouté avant %s ; son débit, sa pression et son enthalpie "
                  "sont ceux par défaut, à renseigner." % _nom(eq[s.liaisons[-1].vers]))


# ---------------------------------------------------------------------------
def _ordre_prises(s, e, variante_):
    """(entrées, sorties) dans l'ordre des prises du nœud. Deux courants : la prise 1 est le
    fluide chaud des échangeurs (froid pour le groupe froid, air pour la batterie à eau)."""
    ent, sor = _entrees(s, e.id), _sorties(s, e.id)
    if variante_[1] != 2 or variante_[2] != 2 or len(ent) != 2:
        return ent, sor
    if e.type in ("ballon", "bouteille"):
        return ent, sor
    eq = s.par_id()

    def temperature(l):
        return next((v.valeur for v in eq[l.de].valeurs if v.grandeur == "temperature"), None)

    premier = "froid" if e.type == "groupe_froid" else "chaud"
    lu = True
    ta, tb = temperature(ent[0]), temperature(ent[1])
    if e.type == "batterie_chaude":
        air = [type_de(eq[l.de].type).domaine == "air" for l in ent]
        lu = air[0] != air[1]
        if air[1] and not air[0]:
            ent.reverse()
    elif ent[0].cote or ent[1].cote:
        if ent[1].cote == premier or (ent[0].cote and ent[0].cote != premier):
            ent.reverse()
    elif ta is not None and tb is not None and ta != tb:
        if (ta < tb) == (premier == "chaud"):
            ent.reverse()
    else:
        lu = False
    if not lu:
        s.avertir("%s : côtés des deux courants supposés (entrée 1 = %s)."
                  % (_nom(e), "air" if e.type == "batterie_chaude" else "fluide " + premier))
    if len(sor) == 2:                                # la sortie d'un courant fait face à son entrée
        cx, cy = e.centre

        def dir_(p, autre):
            x, y = p if p else eq[autre].centre
            n = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 or 1.0
            return (x - cx) / n, (y - cy) / n

        de = [dir_(l.point_vers, l.de) for l in ent]
        ds = [dir_(l.point_de, l.vers) for l in sor]

        def face(i, j):
            return de[i][0] * ds[j][0] + de[i][1] * ds[j][1]

        if face(0, 1) + face(1, 0) < face(0, 0) + face(1, 1):
            sor.reverse()
    return ent, sor


def _parametres(s, e, op, champs, choix):
    """Valeurs à écrire dans le nœud ; signale ce qui reste au défaut ou n'est pas placé."""
    p = dict(type_de(e.type).reglages)
    places = set()
    if op in (10, 965):
        fluide = e.fluide or s.fluide
        options = choix.get("fluid", [])
        if fluide not in options:
            fluide = next((o for o in options if o.lower() == str(fluide).lower()), None)
        if fluide is None:
            fluide = FLUIDE_SUPPOSE
            s.avertir("%s : fluide non lu, eau supposée." % _nom(e))
        p["fluid"] = fluide
    vals = {}
    for v in e.valeurs:
        vals.setdefault(v.grandeur, v)
    if op == 10:
        manque = []
        for g, champ in (("debit", "f"), ("temperature", "t"), ("pression", "p")):
            if g in vals:
                p[champ] = vals[g].valeur
                places.add(g)
                if g == "debit":
                    p["flow_unit"] = vals[g].unite
            else:
                manque.append(_GRANDEURS[g])
        if manque:
            s.avertir("%s : %s non lu(s), valeur par défaut du nœud." % (_nom(e), ", ".join(manque)))
    elif op == 170:
        for g, champ in (("debit", "vflow"), ("temperature", "t"), ("humidite", "rh")):
            if g in vals and (g != "debit" or vals[g].unite == "m3/h"):
                p[champ] = vals[g].valeur
                places.add(g)
    elif op == 30 and "pression" in vals:
        p["pimp"] = vals["pression"].valeur
        places.add("pression")
    else:
        for g, table in type_de(e.type).valeurs.items():
            if g in vals and all(c in champs or c in choix for c in table) and not set(table) & set(p):
                for c, v in table.items():
                    p[c] = vals[g].valeur if v == "{}" else v
                places.add(g)
        attendues = [_GRANDEURS[g] for g in type_de(e.type).valeurs]
        if attendues and not places:
            s.avertir("%s : aucun réglage lu (%s) ; valeurs par défaut du nœud." % (_nom(e), " ou ".join(attendues)))
        elif not attendues and champs and e.type not in ("bouclage", "melangeur", "diviseur", "sortie", "sortie_air"):
            s.avertir("%s : réglages par défaut du nœud, à renseigner." % _nom(e))
    for v in e.valeurs:
        if v.grandeur not in places or v is not vals[v.grandeur]:
            s.avertir("%s : %s lue (%g %s) non reportée dans le nœud."
                      % (_nom(e), _GRANDEURS.get(v.grandeur, v.grandeur), v.valeur, v.unite))
    return p


def _positions(s):
    """Disposition du dessin, mise à l'échelle des nœuds puis desserrée."""
    pts = {e.id: list(e.centre) for e in s.equipements}
    ids = list(pts)
    if len(ids) > 1:
        plus_proche = sorted(min(((pts[a][0] - pts[b][0]) ** 2 + (pts[a][1] - pts[b][1]) ** 2) ** 0.5
                                 for b in ids if b != a) for a in ids)
        k = PAS / max(1.0, plus_proche[len(ids) // 2])
        for p in pts.values():
            p[0], p[1] = (p[0] - s.largeur / 2.0) * k, (p[1] - s.hauteur / 2.0) * k
        mini = 0.65 * PAS
        for _ in range(60):
            bouge = False
            for i, a in enumerate(ids):
                for b in ids[i + 1:]:
                    dx, dy = pts[b][0] - pts[a][0], pts[b][1] - pts[a][1]
                    if abs(dx) < mini and abs(dy) < mini:
                        axe = 0 if abs(dx) >= abs(dy) else 1
                        ecart = (mini - abs((dx, dy)[axe])) / 2.0 + 0.5
                        signe = 1.0 if (dx, dy)[axe] >= 0 else -1.0
                        pts[a][axe] -= signe * ecart
                        pts[b][axe] += signe * ecart
                        bouge = True
            if not bouge:
                break
        for axe in (0, 1):                           # longues lignes droites raccourcies
            vals = sorted({p[axe] for p in pts.values()})
            place = {vals[0]: vals[0]}
            for a, b in zip(vals, vals[1:]):
                place[b] = place[a] + min(b - a, ECART_MAX * PAS)
            for p in pts.values():
                p[axe] = place[p[axe]]
    return pts


def _orienter(noeud):
    """Tourne ou retourne le symbole pour que ses prises regardent leurs voisins : la scène
    garde la disposition du dessin, où une boucle ne se lit pas de gauche à droite."""
    from PyqtSimulator import scene_layout as sl
    if not (hasattr(noeud, "set_rotation") and hasattr(noeud, "set_mirror")):
        return
    notes = {}
    try:
        for angle in (0.0, 90.0, 180.0, 270.0):
            for miroir in (False, True):
                noeud._rotation, noeud._mirror = angle, miroir
                notes[(angle, miroir)] = sl._accord_des_branchements(noeud)
    finally:
        noeud._rotation, noeud._mirror = 0.0, False
    # tourner coûte plus que retourner, retourner plus que laisser droit
    angle, miroir = max(notes, key=lambda c: notes[c] - (sl.ROTATION_MARGIN if c[0] else 0.0)
                        - (sl.MIRROR_MARGIN if c[1] else 0.0) - c[0] * 1e-6)
    if angle or miroir:
        noeud.set_rotation(angle)
        noeud.set_mirror(miroir)


def construire(scene, schema, origine=""):
    """Ajoute à ``scene`` la proposition tirée de ``schema``.

    Rend (nœuds par identifiant d'équipement, avertissements)."""
    from NodeEditor.nodeeditor.node_edge import EDGE_TYPE_ORTHOGONAL, Edge
    from PyqtSimulator.calc_conf import OP_NODE_TEXT_NOTE, get_class_from_opcode
    s = preparer(schema)
    pos = _positions(s)
    noeuds, prises = {}, {}
    for e in s.equipements:
        v = variante(s, e)
        classe = get_class_from_opcode(v[0])
        n = classe(scene)
        champs = {f[0] for f in getattr(classe, "FIELDS", [])}
        choix = {c[0]: list(c[2]) for c in getattr(classe, "CHOICES", [])}
        for cle, val in _parametres(s, e, v[0], champs, choix).items():
            if cle in champs:
                n.set_param_text(cle, "%.10g" % val if isinstance(val, float) else str(val))
            else:
                n.set_choice_text(cle, str(val))
        n.setPos(*pos[e.id])
        if e.nom:
            n.set_node_display_options(display_name=e.nom[:60], show_name=True)
        noeuds[e.id] = n
        ent, sor = _ordre_prises(s, e, v)
        for k, l in enumerate(ent):
            prises[(id(l), "vers")] = k
        for k, l in enumerate(sor):
            prises[(id(l), "de")] = k
    for l in s.liaisons:
        a, b = noeuds[l.de], noeuds[l.vers]
        Edge(scene, a.outputs[prises[(id(l), "de")]], b.inputs[prises[(id(l), "vers")]],
             edge_type=EDGE_TYPE_ORTHOGONAL)
    for n in noeuds.values():
        _orienter(n)
    if noeuds:
        note = get_class_from_opcode(OP_NODE_TEXT_NOTE)(scene)
        note.set_param_text("text", "Proposition lue sur « %s » : %d point(s) à vérifier."
                            % (origine or "schéma", len(s.avertissements)))
        note.setPos(min(p[0] for p in pos.values()), min(p[1] for p in pos.values()) - 220)
        note.evalImplementation()                    # affiche le texte ; aucun calcul
    return noeuds, s.avertissements
