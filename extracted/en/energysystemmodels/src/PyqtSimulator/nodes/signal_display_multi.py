# -*- coding: utf-8 -*-
"""Nœud Afficheur multi-signaux.

Variante de l'Afficheur (op 920, inchangé) qui montre PLUSIEURS grandeurs d'un
même équipement dans un seul badge, une par ligne, chacune avec son libellé, sa
valeur et son unité. Un seul nœud suffit donc là où l'on poserait N afficheurs,
et le schéma porte lui-même les résultats (pas de tableau à côté).

Câblage : un lien de signal vers l'équipement source (n'importe quel attribut,
il ne sert qu'à désigner l'équipement). Les grandeurs affichées sont listées
dans le champ « Lignes » :

    attribut|libellé|unité|décimales|facteur ; attribut2|... ; ...

Un attribut peut être un RAPPORT entre deux équipements de la scène,
``Nœud.attr / Nœud.attr`` (valeurs absolues), par exemple le rendement global
``Heater_Cooler.heat_duty_kW / Chaudière GN.fuel_input_hhv_kW|Rendement|%|1|100``.

Un attribut peut aussi être une EXPRESSION entre équipements (24/12/2026) : sommes,
différences, produits, quotients, parenthèses et nombres, par exemple le COP d'une
pompe à chaleur à désurchauffeur ``(Désurchauffeur.qdesu + Condenseur.qcond) /
Compresseur.qcomp`` ou un travail net ``Turbine.qturb - Pompe.q``. Une référence
s'écrit ``Titre du nœud.attribut`` (espaces et accents admis, ``Titre#2`` pour le
deuxième nœud de même titre). Règle des signes :

* la forme historique à deux termes ``Nœud.attr / Nœud.attr`` garde son résultat :
  le rapport des VALEURS ABSOLUES ;
* toute autre expression (parenthèses, +, -, *, plusieurs termes) respecte les
  signes des valeurs et ceux qui sont écrits.

Expression invalide, terme absent ou division par zéro : la ligne montre « — ».
L'expression est analysée (module ``ast``), jamais exécutée.

Une ligne du champ « Lignes » qui commence par ``^`` est montrée EN TÊTE, avant les
lignes portées par les liens de signal (grandeur de synthèse : COP, rendement) ;
sans ``^``, l'ordre historique est gardé (liens d'abord).

Seul l'attribut est obligatoire. Libellé par défaut : le libellé métier de
l'attribut. Décimales par défaut : 1. Facteur par défaut : 1 (ex. 0.001 pour
passer de kW à MW). Une ligne vide ou ``-`` insère un séparateur.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_SIGNAL_MULTI_DISPLAY
from PyqtSimulator.nodes.signal_display import CalcNode_SignalDisplay
from PyqtSimulator.nodes.esm_node_helpers import fmt
from PyqtSimulator.nodes.signal_bus import (
    node_signal_labels, _links, _resolve_node_ref, read_emitted,
)
from PyQt5.QtGui import QFontMetrics

import ast
import re

_EXPRESSION = re.compile(r"[-+*/()]")
_REFERENCE = re.compile(r"(#\d+)?\s*\.\s*([A-Za-z_]\w*)")


def _calcule(arbre, valeurs):
    """Valeur d'un arbre d'expression réduit à + - * /, parenthèses, nombres et références."""
    if isinstance(arbre, ast.Expression):
        return _calcule(arbre.body, valeurs)
    if isinstance(arbre, ast.Constant) and isinstance(arbre.value, (int, float)) \
            and not isinstance(arbre.value, bool):
        return float(arbre.value)
    if isinstance(arbre, ast.Name) and arbre.id in valeurs:
        return valeurs[arbre.id]
    if isinstance(arbre, ast.UnaryOp) and isinstance(arbre.op, (ast.UAdd, ast.USub)):
        v = _calcule(arbre.operand, valeurs)
        return -v if isinstance(arbre.op, ast.USub) else v
    if isinstance(arbre, ast.BinOp) and isinstance(arbre.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
        a, b = _calcule(arbre.left, valeurs), _calcule(arbre.right, valeurs)
        if isinstance(arbre.op, ast.Add):
            return a + b
        if isinstance(arbre.op, ast.Sub):
            return a - b
        if isinstance(arbre.op, ast.Mult):
            return a * b
        return a / b
    raise ValueError("expression non admise")


def parse_lines(spec):
    """'a|Libellé|kW|0|1 ; b' -> [(attr, libellé|None, unité, décimales, facteur)]."""
    rows = []
    for raw in str(spec or "").replace("\n", ";").split(";"):
        raw = raw.strip()
        if raw in ("", "-"):
            if rows and rows[-1] is not None:
                rows.append(None)           # séparateur
            continue
        p = [x.strip() for x in raw.split("|")]
        attr = p[0]
        label = p[1] if len(p) > 1 and p[1] else None
        unit = p[2] if len(p) > 2 else ""
        try:
            dec = int(p[3]) if len(p) > 3 and p[3] != "" else 1
        except ValueError:
            dec = 1
        try:
            factor = float(p[4]) if len(p) > 4 and p[4] != "" else 1.0
        except ValueError:
            factor = 1.0
        rows.append((attr, label, unit, max(0, min(12, dec)), factor))
    while rows and rows[-1] is None:
        rows.pop()
    return rows


@register_node(OP_NODE_SIGNAL_MULTI_DISPLAY)
class CalcNode_SignalMultiDisplay(CalcNode_SignalDisplay):
    icon = "icons/signal_afficheur_multi.svg"
    op_code = OP_NODE_SIGNAL_MULTI_DISPLAY
    op_title = "Afficheur multi-signaux"
    content_label_objname = "calc_node_signal_multi_display"
    INPUTS = []
    OUTPUTS = []
    COMPACT_HEIGHT = 58
    COMPACT_WIDTH = 120
    COMPACT_RESULT_STYLE = (
        'QLabel { background-color: #161a1f; color: #7bf2ff; '
        'border: 1px solid #6a7a88; border-radius: 4px; '
        'padding: 2px 6px; font-size: 8px; font-weight: 600; '
        'qproperty-alignment: AlignLeft; }'
    )
    CHOICES = []
    FIELDS = [
        ("lines", "Lignes (attribut|libellé|unité|décimales|facteur ; …)", ""),
    ]
    RESULTS = [
        ("display", "Afficheur"),
        ("val", "Valeurs"),
        ("src", "Source"),
    ]

    # -- géométrie : le cadre est le badge peint, ancré par son bord BAS --------
    #
    # Avant le 2026-11-24 (item 2k de la loop), le cadre valait
    # max(58, n × hauteur de ligne + 16) avec une marge haute de 8 : un badge
    # d'une ligne (≈ 14 unités peintes) déclarait 58 unités, et le vide au-dessus
    # s'ajoutait à chaque figure exportée ; au-delà de 3 lignes, le badge
    # débordait SOUS le cadre (9 lignes : 94 peintes de 8 à 102 dans un cadre de
    # 88, socket au milieu du texte). Désormais cadre = badge + BADGE_MARGIN de
    # chaque côté. Le badge est ancré par son bas (côté socket, vers
    # l'équipement) : une scène enregistrée avant 2k (pas de clé
    # ``badge_frame_h``) garde son badge exactement à la même place.
    LEGACY_FRAME_HEIGHT = 58
    LEGACY_TOP_MARGIN = 8
    BADGE_MARGIN = 1

    def _badge_label(self):
        content = getattr(self, "content", None)
        return getattr(content, "result_labels", {}).get("display") if content else None

    def _legacy_badge_bottom(self, lbl):
        """Bas du badge (repère du nœud) avec la géométrie d'avant 2k."""
        fm = QFontMetrics(lbl.font())
        n = len((lbl.text() or "-").split("\n"))
        frame = max(self.LEGACY_FRAME_HEIGHT, int(fm.height()) * n + 16)
        return float(max(frame, self.LEGACY_TOP_MARGIN + int(lbl.sizeHint().height())))

    def _fit_to_badge_text(self, consume_legacy=False):
        content = getattr(self, "content", None)
        gr = getattr(self, "grNode", None)
        lbl = self._badge_label()
        if gr is None or lbl is None:
            return
        try:
            fm = QFontMetrics(lbl.font())
            lines = (lbl.text() or "-").split("\n")
            text_w = max(int(fm.horizontalAdvance(t)) for t in lines)
            w = max(120, text_w + 24)
            m = int(self.BADGE_MARGIN)
            lay = getattr(content, "layout", None)   # ParamContent : attribut, pas méthode
            if callable(lay) and not hasattr(lay, "setContentsMargins"):
                lay = lay()
            if lay is not None:
                lay.setContentsMargins(0, m, 0, m)
            lbl.adjustSize()
            h = int(lbl.sizeHint().height()) + 2 * m
            pos = self.pos
            legacy = getattr(self, "_legacy_anchor", None)
            if legacy is not None and abs(pos.y() - legacy[1]) > 0.5:
                legacy = self._legacy_anchor = None      # déplacé depuis : plus d'héritage
            if legacy is not None:
                # bas du cadre = bas du badge d'avant 2k + la marge basse
                bottom = legacy[0] + self._legacy_badge_bottom(lbl) + m
            else:
                bottom = float(pos.y()) + float(gr.height)
            gr.prepareGeometryChange()
            gr.width, gr.height = float(w), float(h)
            content.setGeometry(0, 0, w, h)
            if lay is not None:
                lay.activate()
            self.setPos(float(pos.x()), bottom - float(h))
            if legacy is not None:
                self._legacy_anchor = None if consume_legacy else (legacy[0], float(self.pos.y()))
            self._relayout_sockets()
        except Exception:
            pass

    def serialize(self):
        res = super().serialize()
        res['badge_frame_h'] = float(getattr(self.grNode, "height", 0.0) or 0.0)
        return res

    def deserialize(self, data, hashmap={}, restore_id=True):
        res = super().deserialize(data, hashmap, restore_id)
        try:
            y = float(self.pos.y())
            if 'badge_frame_h' in data:
                # bas du badge = position enregistrée + cadre enregistré
                self._legacy_anchor = None
                self.grNode.height = float(data['badge_frame_h'])
            else:
                # scène d'avant 2k : (position du cadre de 58, position courante)
                self._legacy_anchor = (y, y)
            self._fit_to_badge_text()
        except Exception:
            pass
        return res

    def getSocketPosition(self, index, position, num_out_of=1):
        # Les largeurs/hauteurs étant celles du nœud, la socket signal est au
        # centre-bas du badge (le calcul mono-ligne du parent ne vaut pas ici).
        if index == getattr(self, "SIGNAL_SOCKET_INDEX", None):
            gr = getattr(self, "grNode", None)
            if gr is not None:
                return [float(gr.width) / 2.0, float(gr.height)]
        return super(CalcNode_SignalDisplay, self).getSocketPosition(index, position, num_out_of)

    def get_symbol_highlight_path(self):
        return None

    def _linked_sources(self):
        scene = getattr(self, "scene", None)
        out = []
        for link in _links(scene):
            if _resolve_node_ref(scene, link.get("tgt")) is self:
                src = _resolve_node_ref(scene, link.get("src"))
                if src is not None and src not in out:
                    out.append(src)
        return out

    def _link_rows(self):
        """Lignes portees par les liens de signal : (ligne parsee, noeud source)."""
        scene = getattr(self, "scene", None)
        out = []
        for link in _links(scene):
            if _resolve_node_ref(scene, link.get("tgt")) is not self:
                continue
            src = _resolve_node_ref(scene, link.get("src"))
            if src is None or not link.get("src_attr"):
                continue
            parsed = parse_lines("%s|%s" % (link["src_attr"], link.get("info") or ""))
            if parsed and parsed[0] is not None:
                out.append((parsed[0], src))
        return out

    def _scene_node(self, ref):
        """Noeud de la scene par titre (« Chaudière GN ») ou titre#n (n-ieme de meme titre)."""
        def norm(t):
            return str(t).strip().lower()
        title, _, nth = str(ref).strip().partition("#")
        found = [n for n in getattr(self.scene, "nodes", []) or []
                 if norm(getattr(n, "op_title", "")) == norm(title)
                 or norm(getattr(n, "title", "")) == norm(title)]
        i = int(nth) - 1 if nth.strip().isdigit() else 0
        return found[i] if 0 <= i < len(found) else None

    def _ratio(self, expr):
        """« Noeud.attr / Noeud.attr » -> |a| / |b| (rendement global entre deux equipements)."""
        try:
            num, den = [t.strip() for t in expr.split("/", 1)]
            vals = []
            for term in (num, den):
                ref, _, attr = term.rpartition(".")
                node = self._scene_node(ref)
                v = read_emitted(node, attr) if node is not None else None
                if v is None:
                    return None
                vals.append(abs(float(v)))
            return vals[0] / vals[1] if vals[1] else None
        except Exception:
            return None

    def _expression(self, expr):
        """Valeur de « (A.x + B.y - C.z) / D.w » ; None si l'expression est invalide, si un terme
        manque ou si l'on divise par zéro. Les signes sont respectés (voir la notice du module)."""
        try:
            texte = str(expr)
            titres = set()
            for n in getattr(self.scene, "nodes", []) or []:
                for t in (getattr(n, "title", ""), getattr(n, "op_title", "")):
                    if str(t or "").strip():
                        titres.add(str(t).strip().lower())
            titres = sorted(titres, key=len, reverse=True)       # le titre le plus long d'abord
            bas = texte.lower()
            valeurs, sortie, i = {}, [], 0
            while i < len(texte):
                pris = None
                if i == 0 or texte[i - 1] in " \t(+-*/":
                    for t in titres:
                        if bas.startswith(t, i):
                            m = _REFERENCE.match(texte, i + len(t))
                            if m:
                                pris = (t + (m.group(1) or ""), m.group(2), m.end())
                                break
                if pris is None:
                    sortie.append(texte[i])
                    i += 1
                    continue
                node = self._scene_node(pris[0])
                v = read_emitted(node, pris[1]) if node is not None else None
                if v is None:
                    return None
                nom = "_r%d" % len(valeurs)
                valeurs[nom] = float(v)
                sortie.append(nom)
                i = pris[2]
            if not valeurs:
                return None
            arbre = ast.parse("".join(sortie).strip(), mode="eval")
            corps = arbre.body
            if isinstance(corps, ast.BinOp) and isinstance(corps.op, ast.Div) \
                    and isinstance(corps.left, ast.Name) and isinstance(corps.right, ast.Name):
                valeurs = {k: abs(x) for k, x in valeurs.items()}      # « A.x / B.y » : valeurs absolues
            v = _calcule(arbre, valeurs)
            return v if v == v and abs(v) != float("inf") else None
        except Exception:
            return None

    def evalImplementation(self):
        sources = self._linked_sources()
        rows, tete = [], []
        for r in parse_lines(self.get_param_text("lines", "")):
            if r is not None and r[0].startswith("^"):           # ligne de synthèse : en tête
                tete.append(((r[0][1:].strip(),) + tuple(r[1:]), None))
            else:
                rows.append((r, None))
        rows = tete + self._link_rows() + rows
        shown, raws = [], []
        for row, pinned in rows:
            if row is None:
                shown.append("")
                continue
            attr, label, unit, dec, factor = row
            value, src_node = None, None
            for s in ([pinned] if pinned is not None else sources):
                try:
                    v = read_emitted(s, attr)
                except Exception:
                    v = None
                if v is not None:
                    value, src_node = v, s
                    break
            if value is None and "/" in attr:
                value = self._ratio(attr)                # forme historique : valeurs absolues
            if value is None and _EXPRESSION.search(attr):
                value = self._expression(attr)
            if label is None:
                label = node_signal_labels(src_node).get(attr, attr) if src_node else attr
            if value is None:
                txt = "—"
            else:
                try:
                    txt = fmt(float(value) * factor, "%%.%df" % dec)
                except (TypeError, ValueError):
                    txt = str(value)
            raws.append(txt)
            shown.append(("%s : %s %s" % (label, txt, unit)).strip() if unit
                         else "%s : %s" % (label, txt))
        self.show_result("display", "\n".join(shown) if shown else "—")
        self._fit_to_badge_text(consume_legacy=True)
        self.show_result("val", " ; ".join(raws))
        self.show_result("src", ", ".join(getattr(s, "op_title", "?") for s in sources) or "—")
        self.value = None
        self.markDirty(False)
        self.markInvalid(False)
        return None
