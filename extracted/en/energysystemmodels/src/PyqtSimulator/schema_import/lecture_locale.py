# -*- coding: utf-8 -*-
"""Lecture LOCALE d'un schéma : noms écrits + formes + lignes -> ``Schema``.

Un équipement est reconnu par son NOM (dans la forme ou à côté) ou son repère non
ambigu (P-101, E-201). Une forme reliée mais sans nom reconnu est gardée « non
identifiée » : l'utilisateur choisit son type. L'extrémité libre d'une ligne devient
une source ou une sortie, qui porte le texte voisin.
"""
from PyqtSimulator.schema_import import catalogue as cat
from PyqtSimulator.schema_import import lecture, symboles, traces
from PyqtSimulator.schema_import.modele import Equipement, Liaison, Schema


def _ecart(a, b):
    dx = max(a[0] - b[2], b[0] - a[2], 0.0)
    dy = max(a[1] - b[3], b[1] - a[3], 0.0)
    return (dx * dx + dy * dy) ** 0.5


def _ecart_point(p, b):
    return _ecart((p[0], p[1], p[0], p[1]), b)


def _dans(p, b):
    return b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3]


def _blocs(textes):
    """Lignes d'une même étiquette (superposées, à moins d'une demi-hauteur) réunies."""
    blocs = []
    for t in sorted(textes, key=lambda t: (t.boite[1], t.boite[0])):
        for b in blocs:
            d = b[-1]
            recouvre = min(t.boite[2], d.boite[2]) - max(t.boite[0], d.boite[0])
            haut = min(t.hauteur, d.hauteur)
            if recouvre > 0.3 * min(t.boite[2] - t.boite[0], d.boite[2] - d.boite[0]) \
                    and -0.5 * haut < t.boite[1] - d.boite[3] < 0.6 * haut:
                b.append(t)
                break
        else:
            blocs.append([t])
    return blocs


def _boite(ts):
    return (min(t.boite[0] for t in ts), min(t.boite[1] for t in ts),
            max(t.boite[2] for t in ts), max(t.boite[3] for t in ts))


def _texte(ts):
    return " ".join(t.texte for t in ts)


def analyser_fichier(chemin, page=0):
    """(Schema, image RVB) lus sur le poste, sans aucun envoi."""
    image, textes, origine = lecture.lire(chemin, page)
    schema = analyser_image(image, textes)
    if origine != "fichier":
        schema.avertissements.insert(0, "Textes lus par reconnaissance optique : relire noms et valeurs.")
    return schema, image


def analyser_image(image, textes):
    h, w = image.shape[:2]
    schema = Schema(float(w), float(h))
    affect = {}                                      # indice de forme -> [Texte]
    libres = []                                      # blocs hors d'une forme

    def nommer(formes):
        """Rattache les textes aux formes ; rend les boîtes des noms sans forme."""
        reste = []
        for t in textes:
            dedans = [i for i, f in enumerate(formes) if _dans(t.centre, f.boite)]
            if dedans:
                i = min(dedans, key=lambda i: (formes[i].boite[2] - formes[i].boite[0])
                        * (formes[i].boite[3] - formes[i].boite[1]))
                affect.setdefault(i, []).append(t)
            else:
                reste.append(t)
        blocs = _blocs(reste)
        nommees = {i for i, ts in affect.items() if cat.reconnaitre(_texte(ts))}
        couples = []
        for k, b in enumerate(blocs):
            if cat.reconnaitre(_texte(b), au_debut=True):
                bb = _boite(b)
                for i, f in enumerate(formes):
                    d = _ecart(bb, f.boite)
                    if i not in nommees and d <= 4.0 * b[0].hauteur:
                        couples.append((d, k, i))
        pris, pseudo = set(), []
        for d, k, i in sorted(couples):
            if k in pris or i in nommees:
                continue
            pris.add(k)
            nommees.add(i)
            affect.setdefault(i, []).extend(blocs[k])
        for k, b in enumerate(blocs):
            if k in pris:
                continue
            nom = cat.reconnaitre(_texte(b), au_debut=True)
            # un nom de courant (« Sortie eau ») se lit au bout de sa ligne : voir _limites
            if nom and nom not in ("source", "sortie", "source_air", "sortie_air"):
                m = 0.3 * b[0].hauteur
                x0, y0, x1, y1 = _boite(b)
                pseudo.append((x0 - m, y0 - m, x1 + m, y1 + m))
                affect[len(formes) + len(pseudo) - 1] = list(b)
            else:
                libres.append(b)
        return pseudo

    tr = traces.analyser(image, textes, lambda t: cat.reconnaitre(t) is not None, nommer)
    relies = {b.forme for r in tr.reseaux for b in r.bornes if b.forme is not None}
    ids = {}
    for i, f in enumerate(tr.formes):
        texte = _texte(affect.get(i, []))
        type_ = cat.reconnaitre(texte)
        if type_ is None and i not in relies:
            continue                                 # cartouche, légende, décor
        devine = None
        if type_ is None and tr.encre is not None:
            type_, _ = symboles.reconnaitre(tr.encre, f.boite)
            devine = type_
        e = Equipement("e%d" % (len(schema.equipements) + 1), type_, texte, f.boite,
                       cat.lire_valeurs(texte), cat.lire_fluide(texte))
        ids[i] = e
        schema.equipements.append(e)
        if devine:
            schema.avertir("%s reconnu par son symbole : « %s », à confirmer."
                           % ("« %s »" % texte if texte else e.id, cat.type_de(type_).libelle
                              + (" (même corps : clapet, détendeur, équilibrage)" if devine == "vanne" else "")))
        if type_ is None:
            schema.avertir("Forme non identifiée %s : choisir son type, ou elle sera ignorée."
                           % ("« %s »" % texte if texte else "sans texte (%s)" % e.id))
        elif i not in relies:
            schema.avertir("« %s » : aucune ligne ne lui a été trouvée." % texte)
    _boucles_de_nom(schema)
    _limites(schema, tr, ids, libres)
    _liaisons(schema, tr, ids)
    _fluide_general(schema, textes)
    return schema


def _boucles_de_nom(schema):
    """Dans un schéma à turbine, une « chaudière » sans autre précision produit de la vapeur."""
    if any(e.type == "turbine" for e in schema.equipements):
        for e in schema.equipements:
            if e.type == "chaudiere":
                e.type = "chaudiere_vapeur"
                schema.avertir("« %s » : lue comme générateur de vapeur, le schéma ayant une turbine." % e.nom)


def _limites(schema, tr, ids, libres):
    """Extrémités libres des lignes -> sources et sorties (type fixé avec le sens)."""
    pris = set()
    candidats = []
    for r in tr.reseaux:
        for b in r.bornes:
            if b.forme is None:
                for k, bloc in enumerate(libres):
                    d = _ecart_point(b.point, _boite(bloc))
                    if d <= 4.0 * bloc[0].hauteur:
                        candidats.append((d, k, b))
    textes = {}
    for d, k, b in sorted(candidats, key=lambda c: c[0]):
        if k not in pris and id(b) not in textes:
            pris.add(k)
            textes[id(b)] = _texte(libres[k])
            # valeurs écrites un peu plus bas ou plus haut que le nom
            for q, autre in enumerate(libres):
                x0, _, x1, _ = _boite(autre)
                a0, _, a1, _ = _boite(libres[k])
                if q not in pris and cat.lire_valeurs(_texte(autre)) and not cat.lire_valeurs(textes[id(b)]) \
                        and min(x1, a1) > max(x0, a0) \
                        and min(_ecart(_boite(autre), _boite(libres[k])),
                                _ecart_point(b.point, _boite(autre))) <= 2.5 * libres[k][0].hauteur:
                    pris.add(q)
                    textes[id(b)] += " " + _texte(autre)
    for r in tr.reseaux:
        for b in r.bornes:
            if b.forme is not None:
                continue
            nom = textes.get(id(b), "")
            x, y = b.point
            e = Equipement("e%d" % (len(schema.equipements) + 1), None, nom, (x - 20, y - 20, x + 20, y + 20),
                           cat.lire_valeurs(nom), cat.lire_fluide(nom))
            t = cat.reconnaitre(nom, au_debut=True)
            attendu = _SENS_IMPOSE.get(t)
            if attendu and b.sens and b.sens != attendu:
                schema.avertir("« %s » : son nom contredit le sens de la flèche, qui est suivi." % nom)
            if t in ("source", "source_air"):
                b.sens = b.sens or "depart"
            elif t in ("sortie", "sortie_air"):
                b.sens = b.sens or "arrivee"
            e.type = t if t in ("source", "sortie", "source_air", "sortie_air") else "limite"
            b.forme = -len(schema.equipements) - 1
            ids[b.forme] = e
            schema.equipements.append(e)
    # valeurs isolées : montrées, jamais attribuées au hasard
    for k, bloc in enumerate(libres):
        if k not in pris and cat.lire_valeurs(_texte(bloc)):
            schema.avertir("Valeur lue mais non attribuée : « %s »." % _texte(bloc))


_SENS_IMPOSE = {"source": "depart", "source_air": "depart", "sortie": "arrivee", "sortie_air": "arrivee"}


def _liaisons(schema, tr, ids):
    """Sens de chaque ligne (flèche, sinon continuité, sinon gauche -> droite), puis liaisons."""
    reseaux = []
    for r in tr.reseaux:
        bornes, vus = [], set()
        for b in r.bornes:                           # deux contacts voisins sur une forme : un seul raccord
            cle = (b.forme, round(b.point[0] / 25.0), round(b.point[1] / 25.0))
            if cle not in vus:
                vus.add(cle)
                bornes.append(b)
        if len(bornes) >= 2 and len({b.forme for b in bornes}) >= 2:
            reseaux.append((r, bornes))
    sens = {}
    for r, bornes in reseaux:
        for b in bornes:
            sens[id(b)] = b.sens or _SENS_IMPOSE.get(ids[b.forme].type)
    inverse = {"depart": "arrivee", "arrivee": "depart"}

    def propager():
        bouge = True
        while bouge:
            bouge = False
            for r, bornes in reseaux:                # un réseau a au moins un départ et une arrivée
                manque = [b for b in bornes if sens[id(b)] is None]
                connus = {sens[id(b)] for b in bornes} - {None}
                if len(manque) == 1 and len(connus) == 1:
                    sens[id(manque[0])] = inverse[connus.pop()]
                    bouge = True
            for i, e in ids.items():                 # un équipement traversé : une entrée, une sortie
                siens = [(b, r) for r, bornes in reseaux for b in bornes if b.forme == i]
                if len(siens) == 2 and e.type not in ("limite", None):
                    (a, _), (b, _) = siens
                    for x, y in ((a, b), (b, a)):
                        if sens[id(x)] is None and sens[id(y)] is not None:
                            sens[id(x)] = inverse[sens[id(y)]]
                            bouge = True

    propager()
    # ce que flèches et continuité n'ont pas établi est supposé, y compris de proche en proche
    supposes = {id(r) for r, bornes in reseaux if any(sens[id(b)] is None for b in bornes)}
    for r, bornes in sorted(reseaux, key=lambda q: min(b.point[0] for b in q[1])):
        if any(sens[id(b)] is None for b in bornes):
            manque = sorted((b for b in bornes if sens[id(b)] is None), key=lambda b: b.point)
            connus = {sens[id(b)] for b in bornes} - {None}
            if "depart" not in connus:
                sens[id(manque.pop(0))] = "depart"
            for b in manque:
                sens[id(b)] = "arrivee"
            propager()

    for r, bornes in reseaux:
        dep = [b for b in bornes if sens[id(b)] == "depart"]
        arr = [b for b in bornes if sens[id(b)] == "arrivee"]
        for b in bornes:
            e = ids[b.forme]
            if e.type == "limite":
                e.type = "source" if sens[id(b)] == "depart" else "sortie"
        if not dep or not arr:
            schema.avertir("Ligne incohérente ignorée entre %s : toutes ses flèches ont le même sens."
                           % ", ".join("« %s »" % (ids[b.forme].nom or ids[b.forme].id) for b in bornes))
            continue
        lu = id(r) not in supposes
        x, y = r.centre
        amont, aval = [(ids[b.forme].id, b.point) for b in dep], [(ids[b.forme].id, b.point) for b in arr]
        if len(dep) > 1:
            m = _jonction(schema, "melangeur", x - (30 if len(arr) > 1 else 0), y)
            for i, p in amont:
                schema.liaisons.append(Liaison(i, m, lu, point_de=p))
            amont = [(m, None)]
        if len(arr) > 1:
            d = _jonction(schema, "diviseur", x + (30 if len(dep) > 1 else 0), y)
            schema.liaisons.append(Liaison(amont[0][0], d, lu, point_de=amont[0][1]))
            amont = [(d, None)]
        for i, p in aval:
            schema.liaisons.append(Liaison(amont[0][0], i, lu, point_de=amont[0][1], point_vers=p))
        if not lu:
            schema.avertir("Sens supposé (aucune flèche) entre %s." % " et ".join(
                "« %s »" % (ids[b.forme].nom or ids[b.forme].id) for b in dep + arr))
    for e in schema.equipements:                     # limite d'un réseau écarté
        if e.type == "limite":
            e.type = None
    lies = {x for l in schema.liaisons for x in (l.de, l.vers)}
    schema.equipements = [e for e in schema.equipements if e.type is not None or e.id in lies]


def _jonction(schema, type_, x, y):
    e = Equipement("e%d" % (len(schema.equipements) + 1), type_, "", (x - 15, y - 15, x + 15, y + 15))
    schema.equipements.append(e)
    return e.id


def _fluide_general(schema, textes):
    """Fluide écrit dans un titre : retenu s'il est le seul du dessin."""
    lus = {f for f in (cat.lire_fluide(t.texte) for t in textes) if f}
    if len(lus) == 1:
        schema.fluide = lus.pop()
