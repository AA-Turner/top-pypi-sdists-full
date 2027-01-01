# -*- coding: utf-8 -*-
"""Reconnaissance optique, lancée dans un AUTRE processus par ``lecture``.

    python _ocr.py image.npy textes.json

onnxruntime ne se charge pas après PyQt5 (violation d'accès mesurée sous Windows, conflit de
bibliothèques C++) et emporterait l'application."""
import json
import sys


def lire(moteur, image):
    resultat, _ = moteur(image[:, :, ::-1].copy())
    return [[[[float(v) for v in p] for p in c], str(t), float(s)] for c, t, s in resultat or []]


def principal(entree, sortie):
    del sys.path[0]                                  # le dossier de ce script : rien à y importer
    try:
        from rapidocr_onnxruntime import RapidOCR
    except ImportError as e:
        print(json.dumps({"absente": str(e)}))
        return
    import numpy as np
    with open(sortie, "w", encoding="utf-8") as f:
        json.dump(lire(RapidOCR(), np.load(entree)), f)
    print(json.dumps({"ok": True}))


if __name__ == "__main__":
    principal(sys.argv[1], sys.argv[2])
