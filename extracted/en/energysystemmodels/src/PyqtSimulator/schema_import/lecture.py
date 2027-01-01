# -*- coding: utf-8 -*-
"""Fichier (SVG, PDF, image) -> image RVB et textes placés.

Les textes du SVG et du PDF sont lus dans le fichier : exacts, sans reconnaissance.
Un document scanné, ou dont les textes sont vectorisés, passe par RapidOCR, qui
s'exécute sur le poste (aucun envoi)."""
import json
import os
import re
import subprocess
import sys
import tempfile

import numpy as np

from PyqtSimulator.schema_import.modele import LectureImpossible, Texte

#: Grand côté de l'image de travail (px) : un trait fin y garde 2 à 4 px.
GRAND_COTE = 2400
GRAND_COTE_MIN = 1400
INSTALLER = 'pip install --upgrade "energysystemmodels[schema]"'

IMAGES = (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp", ".gif")
FILTRE_FICHIERS = "Schémas (*.svg *.pdf %s);;Tous les fichiers (*)" % " ".join("*" + e for e in IMAGES)


def _absente(paquet, erreur):
    return LectureImpossible("Bibliothèque absente (%s : %s). Installer : %s" % (paquet, erreur, INSTALLER))


def nombre_de_pages(chemin):
    if not chemin.lower().endswith(".pdf"):
        return 1
    doc = _pdf(chemin)
    try:
        return len(doc)
    finally:
        doc.close()


def lire(chemin, page=0):
    """(image RVB uint8, [Texte], « fichier » ou « reconnaissance optique »)."""
    if not os.path.isfile(chemin):
        raise LectureImpossible("Fichier introuvable : %s" % chemin)
    ext = os.path.splitext(chemin)[1].lower()
    if ext == ".svg":
        image, textes = _lire_svg(chemin)
    elif ext == ".pdf":
        image, textes = _lire_pdf(chemin, page)
    elif ext in IMAGES:
        image, textes = _lire_image(chemin), []
    else:
        raise LectureImpossible("Format non pris en charge : « %s » (SVG, PDF ou image)." % ext)
    if textes:
        return image, textes, "fichier"
    return image, reconnaissance_optique(image), "reconnaissance optique"


# ---------------------------------------------------------------------------
def _lire_image(chemin):
    from PIL import Image, ImageOps
    try:
        with Image.open(chemin) as im:
            im = ImageOps.exif_transpose(im)
            if im.mode in ("RGBA", "LA", "P"):       # transparence sur fond blanc
                im = im.convert("RGBA")
                fond = Image.new("RGBA", im.size, "white")
                im = Image.alpha_composite(fond, im)
            im = im.convert("RGB")
            cote = max(im.size)
            cible = min(max(cote, GRAND_COTE_MIN), GRAND_COTE)
            if cible != cote:
                k = cible / float(cote)
                im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
            return np.array(im)
    except LectureImpossible:
        raise
    except Exception as e:
        raise LectureImpossible("Image illisible : %s" % e)


# ---------------------------------------------------------------------------
def _pdf(chemin):
    try:
        import pypdfium2 as pdfium
    except ImportError as e:
        raise _absente("pypdfium2", e)
    try:
        return pdfium.PdfDocument(chemin)
    except Exception as e:
        raise LectureImpossible("PDF illisible (protégé ou endommagé) : %s" % e)


def _lire_pdf(chemin, page):
    doc = _pdf(chemin)
    p = tp = bitmap = None
    try:
        if not 0 <= page < len(doc):
            raise LectureImpossible("Page %d absente : le PDF en a %d." % (page + 1, len(doc)))
        p = doc[page]
        bitmap = p.render(scale=GRAND_COTE / max(p.get_size()))
        image = np.array(bitmap.to_pil().convert("RGB"))
        conv = bitmap.get_posconv(p)
        tp = p.get_textpage()
        textes = []
        for i in range(tp.count_rects()):
            g, b, d, h = tp.get_rect(i)
            t = " ".join(tp.get_text_bounded(g, b, d, h).split())
            if t:
                (xa, ya), (xb, yb) = conv.to_bitmap(g, h), conv.to_bitmap(d, b)
                textes.append(Texte(t, (min(xa, xb), min(ya, yb), max(xa, xb), max(ya, yb))))
        return image, _sans_doublon(textes)
    finally:
        # du plus interne au document : pdfium plante si le document est libéré avant ses pages
        for objet in (tp, bitmap, p, doc):
            if objet is not None:
                objet.close()


def _sans_doublon(textes):
    vus, garde = set(), []
    for t in textes:
        cle = (t.texte, tuple(round(v / 4.0) for v in t.boite))
        if cle not in vus:
            vus.add(cle)
            garde.append(t)
    return garde


# ---------------------------------------------------------------------------
def _lire_svg(chemin):
    import xml.etree.ElementTree as ET
    try:
        racine = ET.parse(chemin).getroot()
    except (ET.ParseError, OSError) as e:
        raise LectureImpossible("SVG illisible : %s" % e)
    # Les textes, lus dans le fichier, ne sont PAS dessinés : aucune lettre à effacer, et le
    # résultat ne dépend pas des polices du poste.
    textes = []
    _textes_svg(racine, np.eye(3), {"font-size": "16", "text-anchor": "start"}, textes)
    if textes:
        for parent in list(racine.iter()):
            for e in list(parent):
                if str(e.tag).rsplit("}", 1)[-1] in ("text", "foreignObject"):
                    parent.remove(e)
    image, (vx, vy), k = _rendre_svg(racine)
    for t in textes:
        a, b, c, d = t.boite
        t.boite = tuple((v - o) * k for v, o in zip((a, b, c, d), (vx, vy) * 2))
    return image, textes


def _rendre_svg(racine):
    """(image RVB, origine du viewBox, px par unité). Seule étape qui emploie Qt : la version
    web la remplace."""
    from PyQt5.QtCore import QByteArray, QRectF, Qt
    from PyQt5.QtGui import QImage, QPainter
    from PyQt5.QtSvg import QSvgRenderer
    import xml.etree.ElementTree as ET
    # QtSvg cherche « xlink:href » à la lettre : sans ces préfixes les images disparaissent
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
    rendu = QSvgRenderer(QByteArray(ET.tostring(racine)))
    if not rendu.isValid():
        raise LectureImpossible("SVG illisible.")
    vb = rendu.viewBoxF()
    if vb.width() <= 0 or vb.height() <= 0:
        raise LectureImpossible("SVG sans dimensions (viewBox absent).")
    k = GRAND_COTE / max(vb.width(), vb.height())
    w, h = max(1, round(vb.width() * k)), max(1, round(vb.height() * k))
    im = QImage(w, h, QImage.Format_RGB888)
    im.fill(Qt.white)
    peintre = QPainter(im)
    peintre.setRenderHint(QPainter.Antialiasing)
    rendu.render(peintre, QRectF(0, 0, w, h))
    peintre.end()
    octets = im.constBits()
    octets.setsize(im.byteCount())
    image = np.frombuffer(octets, np.uint8).reshape(h, im.bytesPerLine())[:, :w * 3].reshape(h, w, 3).copy()
    return image, (vb.x(), vb.y()), k


_NOMBRE = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def _nombres(s):
    return [float(x) for x in _NOMBRE.findall(s or "")]


def _transformation(s):
    m = np.eye(3)
    for nom, args in re.findall(r"(\w+)\s*\(([^)]*)\)", s or ""):
        a = _nombres(args)
        t = np.eye(3)
        if nom == "matrix" and len(a) == 6:
            t = np.array([[a[0], a[2], a[4]], [a[1], a[3], a[5]], [0, 0, 1.0]])
        elif nom == "translate" and a:
            t[0, 2], t[1, 2] = a[0], a[1] if len(a) > 1 else 0.0
        elif nom == "scale" and a:
            t[0, 0], t[1, 1] = a[0], a[1] if len(a) > 1 else a[0]
        elif nom == "rotate" and a:
            c, s_ = np.cos(np.radians(a[0])), np.sin(np.radians(a[0]))
            t[:2, :2] = [[c, -s_], [s_, c]]
            if len(a) == 3:
                va, vr = np.eye(3), np.eye(3)
                va[:2, 2], vr[:2, 2] = a[1:], [-a[1], -a[2]]
                t = va @ t @ vr
        m = m @ t
    return m


def _style(el, herite):
    st = dict(herite)
    for cle in ("font-size", "text-anchor", "display", "visibility"):
        if el.get(cle):
            st[cle] = el.get(cle)
    for morceau in (el.get("style") or "").split(";"):
        if ":" in morceau:
            c, v = morceau.split(":", 1)
            st[c.strip()] = v.strip()
    return st


def _textes_svg(el, matrice, herite, sortie):
    nom = el.tag.rsplit("}", 1)[-1] if isinstance(el.tag, str) else ""
    if nom in ("defs", "symbol", "clipPath", "mask", "metadata", "title", "desc", "style", "script", "marker"):
        return
    st = _style(el, herite)
    if st.get("display") == "none" or st.get("visibility") == "hidden":
        return
    matrice = matrice @ _transformation(el.get("transform"))
    if nom == "text":
        _lignes_svg(el, matrice, st, sortie)
        return
    if nom == "foreignObject":
        _texte_html(el, matrice, sortie)
        return
    enfants = list(el)
    if nom == "switch":                              # draw.io : le HTML, puis son repli <text>
        replis = [e for e in enfants if str(e.tag).endswith("}text")]
        enfants = replis or enfants
    for e in enfants:
        _textes_svg(e, matrice, st, sortie)


def _lignes_svg(el, matrice, st, sortie):
    """Un <text> donne une ligne par <tspan> repositionné."""
    lignes = []                                      # [x, y, taille, ancre, texte]

    def taille(style):
        n = _nombres(style.get("font-size"))
        return n[0] if n else 16.0

    def ajouter(texte):
        if texte and lignes:
            lignes[-1][4] += texte

    x, y = (_nombres(el.get("x")) or [0.0])[0], (_nombres(el.get("y")) or [0.0])[0]
    lignes.append([x, y, taille(st), st.get("text-anchor", "start"), ""])
    ajouter(el.text)
    for e in el:
        if str(e.tag).endswith("tspan"):
            s2 = _style(e, st)
            fs = taille(s2)
            nx, ny, dy = _nombres(e.get("x")), _nombres(e.get("y")), _nombres(e.get("dy"))
            if ny or dy or (nx and lignes[-1][4].strip()):
                saut = dy[0] * (fs if "em" in (e.get("dy") or "") else 1.0) if dy else 0.0
                lignes.append([nx[0] if nx else x, (ny[0] if ny else lignes[-1][1]) + saut, fs,
                               s2.get("text-anchor", "start"), ""])
            ajouter("".join(e.itertext()))
        ajouter(e.tail)
    for x, y, fs, ancre, t in lignes:
        t = " ".join(t.split())
        if t:
            larg = _largeur(t, fs)
            x0 = x - (larg / 2.0 if ancre == "middle" else larg if ancre == "end" else 0.0)
            sortie.append(_texte_place(t, matrice, x0, y - 0.8 * fs, x0 + larg, y + 0.22 * fs))


#: Largeur moyenne d'un caractère, en part de la taille de police (polices sans empattement).
_CHASSE = 0.52


def _largeur(texte, taille):
    return _CHASSE * taille * len(texte)


def _texte_html(el, matrice, sortie):
    """Étiquette HTML de draw.io : boîte de largeur ``width`` à ``margin-left``, centrée sur
    ``padding-top``."""
    t = " ".join(" ".join(el.itertext()).split())
    if not t:
        return
    css = " ".join(e.get("style") or "" for e in el.iter())

    def px(nom):
        m = re.search(r"(?<![-\w])%s:\s*(-?[\d.]+)px" % nom, css)
        return float(m.group(1)) if m else None

    x, y, larg = px("margin-left"), px("padding-top"), px("width")
    if x is None or y is None:
        x, y = (_nombres(el.get("x")) or [0.0])[0], (_nombres(el.get("y")) or [0.0])[0]
        larg = (_nombres(el.get("width")) or [0.0])[0]
        y += (_nombres(el.get("height")) or [0.0])[0] / 2.0
    fs = px("font-size") or 12.0
    cx, demi = x + (larg or 0.0) / 2.0, _largeur(t, fs) / 2.0
    sortie.append(_texte_place(t, matrice, cx - demi, y - 0.6 * fs, cx + demi, y + 0.6 * fs))


def _texte_place(t, matrice, x0, y0, x1, y1):
    coins = matrice @ np.array([[x0, x1, x0, x1], [y0, y0, y1, y1], [1, 1, 1, 1.0]])
    return Texte(t, (coins[0].min(), coins[1].min(), coins[0].max(), coins[1].max()))


# ---------------------------------------------------------------------------
_COLLES = [(re.compile(r"(\d\s*(?:[°º]\s*C|℃|C|m?bar|[kMm]?Pa|[kM]W|%|(?:kg|N?S?m[3³])/[sh]))(?=\d)"), r"\1 "),
           (re.compile(r"(?<=[a-zà-ÿ]{3})(?=\d)"), " ")]


def _espacer(t):
    """La reconnaissance colle les mots : « 12°C3bar » -> « 12°C 3bar », « neuf5°C » -> « neuf 5°C »."""
    # « ℃ » pour °C ; l'exposant de m³/h lu « μ » (une microheure n'a pas de sens ici)
    t = re.sub(r"[°º]?\s*℃", "°C", t)
    t = re.sub(r"m[μµ]\s*/\s*h", "m³/h", t)
    for motif, par in _COLLES:
        t = motif.sub(par, t)
    return t


#: Lancé dans un autre processus, voir l'en-tête du script.
_SCRIPT_OCR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_ocr.py")
DELAI_OCR = 180                                      # s


def reconnaissance_optique(image, score_min=0.5):
    """[Texte] lus par RapidOCR sur ce poste."""
    textes = []
    for coins, t, score in _lire_lettres(image):
        if score >= score_min and t.strip():
            xs, ys = [c[0] for c in coins], [c[1] for c in coins]
            textes.append(Texte(_espacer(t.strip()), (min(xs), min(ys), max(xs), max(ys))))
    return textes


def _lire_lettres(image):
    """[[coins, texte, score]], dans un autre processus (voir ``_ocr``)."""
    with tempfile.TemporaryDirectory(prefix="esm_schema_") as dossier:
        entree, sortie = os.path.join(dossier, "image.npy"), os.path.join(dossier, "textes.json")
        np.save(entree, image)
        try:
            r = subprocess.run([sys.executable, _SCRIPT_OCR, entree, sortie], cwd=dossier,
                               capture_output=True, text=True, timeout=DELAI_OCR, stdin=subprocess.DEVNULL,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except subprocess.TimeoutExpired:
            raise LectureImpossible("Reconnaissance optique interrompue après %d s." % DELAI_OCR)
        try:
            etat = json.loads(r.stdout.strip().splitlines()[-1])
        except (IndexError, ValueError):
            raise LectureImpossible("Échec de la reconnaissance optique, souvent par manque de mémoire libre : %s"
                                    % ((r.stderr or "").strip().splitlines() or ["code %s" % r.returncode])[-1])
        if "absente" in etat:
            raise _absente("rapidocr-onnxruntime", etat["absente"])
        with open(sortie, encoding="utf-8") as f:
            return json.load(f)
