# -*- coding: utf-8 -*-
"""Équipement dessiné SANS nom : comparaison aux symboles P&ID de la librairie.

Les modèles sont les icônes de ``nodes/icons/pid`` (ISO 10628-2, ISO 14617), passées par
la même détection de formes que le dessin. La reconnaissance est refusée si le meilleur
modèle est trop loin, ou si un autre type d'équipement lui ressemble autant : la forme
reste alors « non identifiée ».
"""
import base64
import json
import os
import zlib

import numpy as np

from PyqtSimulator.schema_import import traces

#: symbole -> type du catalogue
SYMBOLES = {
    "pompe": "pompe", "circulateur": "pompe", "pompe-vol": "pompe",
    "comp-piston": "compresseur_pistons",
    "comp-vis": "compresseur_vis", "comp-scroll": "compresseur_vis",
    "turbine-gaz": "turbine_gaz",
    "ventilateur": "ventilateur", "ventil-centrifuge": "ventilateur", "ventil-axial": "ventilateur",
    "echangeur": "echangeur", "plaques": "echangeur", "double-tube": "echangeur",
    "tubes-calandre": "calandre", "epingle": "calandre", "tete-flottante": "calandre",
    "condenseur": "condenseur", "evaporateur": "evaporateur", "desurchauffeur": "desurchauffeur",
    "detendeur-thermo": "detendeur", "detendeur-elec": "detendeur", "detendeur": "reducteur_pression",
    "chaudiere-tf": "chaudiere", "chaudiere-te": "chaudiere", "chaudiere-elec": "chaudiere_electrique",
    "tour-forcee": "tour", "tour-naturelle": "tour", "aerorefrigerant": "tour",
    "groupe-froid": "groupe_froid", "pac": "groupe_froid", "pv": "capteur_solaire",
    "toit-fixe": "bache", "ballon-v": "ballon", "ballon-h": "ballon",
    "vanne": "vanne", "vanne-opercule": "vanne",
    "vanne-soupape": "vanne", "vanne-sphere": "vanne", "vanne-papillon": "vanne", "vanne-reg": "vanne",
    "vanne-equilibrage": "vanne_equilibrage", "vanne-3v": "vanne_3_voies", "vanne-3v-reg": "vanne_3_voies",
    "clapet": "clapet", "purgeur": "purgeur", "batterie-chaude": "batterie_chaude",
    "batterie-froide": "batterie_froide", "humidificateur": "humidificateur", "filtre-air": "filtre_air",
    "plaques-air": "recuperateur_air", "roue": "roue", "registre": "registre",
}
#: Symboles qui ne donnent AUCUN type : ils ressemblent à un symbole de la table sans en
#: avoir le sens. Le compresseur et la turbine sont le même trapèze, retourné : le dessin
#: seul ne dit pas lequel, l'utilisateur choisit.
#: Un simple rectangle (réservoir ouvert, bouteille de découplage) est la forme de n'importe
#: quelle boîte de schéma-bloc : il ne dit rien non plus.
LEURRES = ("reservoir", "bouteille-decouplage",
           "compresseur", "comp-centrifuge", "detente", "turbine-vapeur", "reduc-conc", "reduc-exc",
           "adoucisseur", "atomiseur", "clapet-pied", "colonne-vrac", "convoyeur-vibrant", "double-enveloppe",
           "four", "h-verin-de", "h-verin-se", "membrane", "moteur", "pompe-membrane", "reacteur", "silencieux",
           "equip-generique", "generateur", "filtre", "colonne", "broyeur", "convoyeur-vis",
           "autoclave", "grille-exterieure", "rechauffeur-elec", "h-limiteur", "fusible", "i-local", "pompe-vide",
           "secheur", "silo", "transfo")
#: Robinetterie au même corps en nœud papillon : « vanne », à préciser par l'utilisateur.
_FAMILLE_VANNE = {"vanne", "clapet", "vanne_equilibrage", "detendeur", "reducteur_pression"}
#: Ressemblance minimale, et avance minimale sur le meilleur modèle d'un AUTRE type.
#: Réglées sur les symboles eux-mêmes, redessinés à d'autres tailles (test_schema_import).
SEUIL = 0.80
AVANCE = 0.05
_COTE = 48
_MODELES = None


def _signature(encre, boite):
    """(vignette centrée réduite, allongement) des traits de la forme."""
    import cv2
    h, w = encre.shape
    x0, y0, x1, y1 = boite
    x0, y0, x1, y1 = max(0, int(x0)), max(0, int(y0)), min(w, int(np.ceil(x1))), min(h, int(np.ceil(y1)))
    if x1 - x0 < 8 or y1 - y0 < 8:
        return None
    ep = traces._epaisseur(encre[y0:y1, x0:x1].copy())
    sq = traces._squelette(encre[y0:y1, x0:x1])      # indépendant de l'épaisseur du trait
    # projection des points du squelette : rien n'est perdu à la réduction
    ys, xs = np.nonzero(sq)
    if len(ys) < 10:
        return None
    m = np.zeros((_COTE, _COTE), np.float32)
    np.add.at(m, ((ys * _COTE / (y1 - y0)).astype(int), (xs * _COTE / (x1 - x0)).astype(int)), 1.0)
    m = cv2.GaussianBlur(np.minimum(m, np.percentile(m[m > 0], 90)), (0, 0), 1.6)
    m -= m.mean()
    return m / (np.linalg.norm(m) or 1.0), (x1 - x0 - ep) / max(1.0, y1 - y0 - ep)


#: Signatures précalculées : ouvrir 88 icônes une à une prend jusqu'à 18 s sur un poste chargé.
#: À refaire par ``python -m PyqtSimulator.schema_import.symboles`` si une icône ou une des
#: tables ci-dessus change (test_schema_import le vérifie).
_FICHIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "symboles.json")


def _modeles():
    """[(symbole, type, signature, allongement)], lus une seule fois."""
    global _MODELES
    if _MODELES is None:
        with open(_FICHIER, encoding="utf-8") as f:
            lus = json.load(f)
        types_ = dict(SYMBOLES, **{i: "?" + i for i in LEURRES})
        _MODELES = []
        for ident, (code, allonge) in lus.items():
            if ident not in types_:
                continue
            m = np.frombuffer(zlib.decompress(base64.b64decode(code)), np.int8).reshape(_COTE, _COTE)
            m = m.astype(np.float32)
            _MODELES.append((ident, types_[ident], m / np.linalg.norm(m), allonge))
    return _MODELES


def ecrire_modeles(chemin=_FICHIER):
    lignes = []
    for ident, _type, m, allonge in calculer_modeles():
        code = base64.b64encode(zlib.compress(np.round(m * 127 / np.abs(m).max()).astype(np.int8).tobytes(), 9))
        lignes.append("%s: [%s, %.4f]" % (json.dumps(ident), json.dumps(code.decode()), allonge))
    with open(chemin, "w", encoding="utf-8", newline="\n") as f:
        f.write("{\n" + ",\n".join(lignes) + "\n}\n")


def calculer_modeles():
    """Signatures tirées des icônes elles-mêmes."""
    from PyQt5.QtCore import QRectF, Qt
    from PyQt5.QtGui import QImage, QPainter
    from PyQt5.QtSvg import QSvgRenderer
    dossier = os.path.join(os.path.dirname(os.path.dirname(__file__)), "nodes", "icons", "pid")
    modeles = []
    for ident, type_ in list(SYMBOLES.items()) + [(i, "?" + i) for i in LEURRES]:
        rendu = QSvgRenderer(os.path.join(dossier, ident + ".svg"))
        vb = rendu.viewBoxF()
        if not rendu.isValid() or vb.width() <= 0:
            continue
        k = 160.0 / max(vb.width(), vb.height())
        w, h, m = int(vb.width() * k), int(vb.height() * k), 40
        im = QImage(w + 2 * m, h + 2 * m, QImage.Format_RGB888)
        im.fill(Qt.white)
        p = QPainter(im)
        p.setRenderHint(QPainter.Antialiasing)
        rendu.render(p, QRectF(m, m, w, h))
        p.end()
        octets = im.constBits()
        octets.setsize(im.byteCount())
        a = np.frombuffer(octets, np.uint8).reshape(im.height(), im.bytesPerLine())[:, :im.width() * 3]
        encre = traces._encre(a.reshape(im.height(), im.width(), 3).copy())
        ep = traces._epaisseur(encre)
        _, formes = traces._formes(encre, ep, [], lambda t: False, part_fond=0.6, part_petite=0.05)
        if not formes:
            continue
        f = max(formes, key=lambda f: (f.boite[2] - f.boite[0]) * (f.boite[3] - f.boite[1]))
        s = _signature(encre, f.boite)
        if s:
            modeles.append((ident, type_) + s)
    return modeles


def reconnaitre(encre, boite):
    """(type, ressemblance) ou (None, meilleure ressemblance)."""
    s = _signature(encre, boite)
    if s is None:
        return None, 0.0
    m, allonge = s
    scores = {}
    for _ident, type_, mod, al in _modeles():
        for tourne in range(4):                      # symbole couché ou retourné
            a = al if tourne % 2 == 0 else 1.0 / al
            if not 0.7 < allonge / a < 1.43:
                continue
            r = np.rot90(mod, tourne)
            c = max(float((m * r).sum()), float((m * r[:, ::-1]).sum()))
            scores[type_] = max(c, scores.get(type_, 0.0))
    if not scores:
        return None, 0.0
    rang = sorted(scores.items(), key=lambda q: -q[1])
    meilleur, score = rang[0]
    if score < SEUIL or meilleur.startswith("?"):
        return None, score
    proches = {t for t, c in rang[1:] if score - c < AVANCE}
    if proches:
        return ("vanne", score) if proches | {meilleur} <= _FAMILLE_VANNE else (None, score)
    return meilleur, score


if __name__ == "__main__":
    from PyQt5.QtGui import QGuiApplication
    _app = QGuiApplication([])
    ecrire_modeles()
