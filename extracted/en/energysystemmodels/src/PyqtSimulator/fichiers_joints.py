# -*- coding: utf-8 -*-
"""Fichiers de mesures enregistrés DANS la scène.

Une scène ne gardait que le chemin de son classeur : déplacée, envoyée à un collègue ou
passée du site au bureau, elle ne le trouvait plus. Le contenu est maintenant joint au
fichier .json, sous la clé ``fichiers_joints`` : {nom: contenu en base64}. Le fichier
d'origine, s'il existe encore, garde la priorité : il peut avoir été mis à jour."""
import base64
import binascii
import hashlib
import os
import tempfile

CLE = "fichiers_joints"
ANCIENNES_CLES = ("fichiers_web",)
#: au-delà, le classeur n'est pas joint : la scène deviendrait trop lourde
TAILLE_MAX = 25_000_000


def _nom(chemin):
    return str(chemin).replace("\\", "/").rsplit("/", 1)[-1]


def _champs(noeud):
    """[(clé, texte)] des champs « Fichier… » renseignés."""
    out = []
    if not hasattr(noeud, "_params"):                # anciens nœuds sans champs
        return out
    for cle, libelle, defaut in getattr(noeud, "FIELDS", []) or []:
        if str(libelle).lower().startswith("fichier"):
            texte = str(noeud.get_param_text(cle, defaut) or "").strip()
            if texte:
                out.append((cle, texte))
    return out


def _exemples():
    return os.path.normpath(os.path.join(os.path.dirname(__file__), "json"))


def _livre(nom):
    for racine, _dossiers, fichiers in os.walk(_exemples()):
        if nom in fichiers:
            return os.path.join(racine, nom)
    return None


def trouver(scene, texte):
    """Chemin réel du fichier : tel quel, à côté de la scène, livré avec les exemples, puis
    joint à la scène. À défaut le texte, que l'appelant dira introuvable."""
    texte = str(texte).strip()
    if not texte or os.path.isfile(texte):
        return texte
    nom = _nom(texte)
    scene_json = getattr(scene, "filename", None)
    if scene_json:
        dossier = os.path.dirname(scene_json)
        for candidat in ([] if os.path.isabs(texte) else [os.path.join(dossier, texte)]) + [os.path.join(dossier, nom)]:
            if nom and os.path.isfile(candidat):
                return candidat
    return _livre(nom) or _extraire(scene, nom) or texte


def _extraire(scene, nom):
    contenu = (getattr(scene, "fichiers_joints", None) or {}).get(nom)
    if not contenu or nom in ("", ".", ".."):
        return None
    try:
        octets = base64.b64decode(contenu, validate=True)
    except (binascii.Error, ValueError):
        return None
    dossier = os.path.join(tempfile.gettempdir(), "esm_scene_" + hashlib.sha256(octets).hexdigest()[:16])
    chemin = os.path.join(dossier, nom)
    if not (os.path.isfile(chemin) and os.path.getsize(chemin) == len(octets)):
        os.makedirs(dossier, exist_ok=True)
        with open(chemin, "wb") as f:
            f.write(octets)
    return chemin


def lire(scene, data):
    """À l'ouverture : retient les fichiers joints au .json."""
    joints = {}
    for cle in ANCIENNES_CLES + (CLE,):
        d = data.get(cle) if isinstance(data, dict) else None
        if isinstance(d, dict):
            joints.update({_nom(k): v for k, v in d.items() if isinstance(v, str)})
    scene.fichiers_joints = joints


def a_joindre(scene):
    """À l'enregistrement : {nom: base64} des fichiers employés par les nœuds, hors exemples livrés."""
    out = {}
    for noeud in getattr(scene, "nodes", []) or []:
        for _cle, texte in _champs(noeud):
            nom, chemin = _nom(texte), trouver(scene, texte)
            if not os.path.isfile(chemin) or os.path.abspath(chemin).startswith(_exemples()) \
                    or os.path.getsize(chemin) > TAILLE_MAX:
                continue
            with open(chemin, "rb") as f:
                out[nom] = base64.b64encode(f.read()).decode("ascii")
    return out
