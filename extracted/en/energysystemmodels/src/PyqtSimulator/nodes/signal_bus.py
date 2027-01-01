# -*- coding: utf-8 -*-
"""Bus de signaux au niveau de la SCENE PyqtSimulator (couche v2, au-dessus de
ThermodynamicCycles.Signals).

Un lien de signal relie un ATTRIBUT du modele d'un noeud emetteur a un ATTRIBUT du
modele d'un noeud recepteur (choisis par l'utilisateur, sens libre). A l'evaluation,
le recepteur INJECTE la valeur emise dans son modele AVANT de calculer, puis calcule
'avec le parametre recu en entree'.

Conventions cote noeud :
  - le noeud stocke son modele calcule dans ``self._model`` (pour introspection/emission) ;
  - au debut de son calcul, apres avoir cree son modele M et fixe ses parametres, il
    appelle ``inject_incoming(self, M)`` puis ``M.calculate()``.
"""
from ThermodynamicCycles.Signals.Signals import apply_signal, list_model_signals


def _resolve_node_ref(scene, ref):
    """Resout une reference de noeud (objet ou id serialise) en objet noeud."""
    if ref is None:
        return None
    if hasattr(ref, "eval"):
        return ref
    try:
        ref_id = int(ref)
    except Exception:
        return None
    for n in getattr(scene, "nodes", []) or []:
        if getattr(n, "id", None) == ref_id:
            return n
    return None


def _links(scene):
    """Liste (creee a la demande) des liens de signaux portes par la scene."""
    if not hasattr(scene, "_signal_links"):
        scene._signal_links = []
    return scene._signal_links


def add_link(scene, src_node, src_attr, tgt_node, tgt_attr, info=None):
    """Ajoute un lien de signal src_node.<src_attr> -> tgt_node.<tgt_attr>.

    `info` : ligne d'information transportee avec le signal, « libelle|unite|decimales|facteur »
    (champs facultatifs). Lue par l'Afficheur multi-signaux ; sans effet sur le calcul."""
    link = dict(src=src_node, src_attr=src_attr, tgt=tgt_node, tgt_attr=tgt_attr)
    if info and str(info).strip():
        link["info"] = str(info).strip()
    _links(scene).append(link)
    return link


def link_signature(link):
    """Identité d'un lien : deux liens de même signature font la même chose."""
    src, tgt = link.get("src"), link.get("tgt")
    return (getattr(src, "id", src), link.get("src_attr"),
            getattr(tgt, "id", tgt), link.get("tgt_attr"))


def links_between(scene, node_a, node_b):
    """Liens de signal entre deux nœuds, dans les deux sens, sans doublon.

    Un lien relie deux NŒUDS, pas une arête : quand plusieurs arêtes de signal
    joignent les mêmes nœuds, chacune doit montrer (et remplacer) tous leurs liens."""
    out, seen = [], set()
    for l in _links(scene):
        if {id(l.get("src")), id(l.get("tgt"))} == {id(node_a), id(node_b)}:
            sig = link_signature(l)
            if sig not in seen:
                seen.add(sig)
                out.append(l)
    return out


def signal_edges_between(scene, node_a, node_b):
    """Arêtes de signal (sockets de type 5 aux deux bouts) joignant les deux nœuds."""
    out = []
    for e in getattr(scene, "edges", []) or []:
        ss, es = getattr(e, "start_socket", None), getattr(e, "end_socket", None)
        if ss is None or es is None:
            continue
        if getattr(ss, "socket_type", None) == 5 and getattr(es, "socket_type", None) == 5                 and {id(ss.node), id(es.node)} == {id(node_a), id(node_b)}:
            out.append(e)
    return out


def attach_links_to_edges(scene, node_a, node_b):
    """Rattache les liens des deux nœuds à TOUTES leurs arêtes de signal."""
    links = links_between(scene, node_a, node_b)
    for e in signal_edges_between(scene, node_a, node_b):
        e._signal_links = list(links)
        e._signal_link = links[0] if links else None
    return links


def remove_links_for(scene, node):
    """Retire les liens touchant `node` (a la suppression d'un noeud/arete)."""
    scene._signal_links = [l for l in _links(scene)
                           if l["src"] is not node and l["tgt"] is not node]


def node_model(node):
    """Modele calcule expose par le noeud (ou None). Un noeud sans modele
    historique (calcule par le solveur nodal, generateur de signal) peut
    exposer `_signal_model` : ses grandeurs emises / recues par signal."""
    model = getattr(node, "_model", None)
    if isinstance(model, dict):                  # résultats rendus en dictionnaire
        from types import SimpleNamespace
        model = SimpleNamespace(**{str(k): v for k, v in model.items()})
    return model if model is not None else getattr(node, "_signal_model", None)


def _nombre_affiche(texte):
    """Nombre d'un résultat affiché (« 12.3 », « 1 234,5 », « 12.3 kW »), sinon None."""
    import re
    t = str(texte).replace("\u202f", "").replace("\xa0", "").strip()
    m = re.fullmatch(r"([-+]?\d+(?: \d{3})*(?:[.,]\d+)?(?:[eE][-+]?\d+)?)(?:\s*[^\d\s]\S{0,11})?", t)
    return float(m.group(1).replace(" ", "").replace(",", ".")) if m else None


def displayed_results(node):
    """{clé: valeur} des résultats numériques affichés par le nœud (`RESULTS`)."""
    lire = getattr(node, "get_result_text", None)
    if lire is None or node.__class__.__name__.startswith("CalcNode_Signal"):
        return {}                                # un afficheur n'émet pas ce qu'il montre
    out = {}
    for ligne in getattr(node, "RESULTS", None) or []:
        v = _nombre_affiche(lire(ligne[0]))
        if v is not None:
            out[str(ligne[0])] = v
    return out


def emitted_signals(node):
    """Tout ce que le nœud peut ÉMETTRE : les grandeurs de son modèle et ses résultats
    affichés. En tête : les grandeurs propres au nœud (`signal_labels()`, les colonnes
    du fichier d'une série chronologique), puis celles qui ont un libellé."""
    out = dict(node_signals(node))
    for k, v in displayed_results(node).items():
        if out.get(k) is None:
            out[k] = v
    labels = node_signal_labels(node)
    propres = list(_own_signal_labels(node))
    return dict(sorted(out.items(), key=lambda t: (
        propres.index(t[0]) if t[0] in propres else len(propres),
        str(labels.get(t[0], t[0])) == t[0])))


def _own_signal_labels(node):
    """{attribut: libellé} connus seulement à l'exécution, dans l'ordre du nœud."""
    lire = getattr(node, "signal_labels", None)
    return dict(lire() or {}) if callable(lire) else {}


def read_emitted(node, attr):
    """Valeur émise : attribut du modèle, à défaut résultat affiché ; None si absente."""
    model = node_model(node)
    v = getattr(model, attr, None) if model is not None else None
    return v if v is not None else displayed_results(node).get(attr)


def nodal_signal_inputs(scene):
    """Signaux recus par les noeuds du SOLVEUR NODAL (12/11/2026).

    Un noeud nodal n'a pas de modele dans lequel `inject_incoming` ecrirait :
    il declare `NODAL_SIGNAL_INPUTS = {attribut de signal: parametre}`, et la
    valeur recue REMPLACE ce parametre dans l'instantane confie au solveur
    (`apply_nodal_signal_inputs`). Le champ saisi n'est pas modifie.

    Rend {id du noeud: {parametre: (valeur, titre de l'emetteur)}}. Une
    source sans valeur lisible est ignoree : le parametre saisi reste."""
    import math
    out = {}
    for link in _links(scene):
        tgt = _resolve_node_ref(scene, link.get("tgt"))
        mapping = dict(getattr(getattr(tgt, "__class__", None), "NODAL_SIGNAL_INPUTS", {}) or {})
        attr = str(link.get("tgt_attr"))
        key = attr[len(PREFIXE_CHAMP):] if attr.startswith(PREFIXE_CHAMP) else mapping.get(attr)
        if tgt is None or key is None:
            continue
        src = _resolve_node_ref(scene, link.get("src"))
        if src is None:
            continue
        if node_model(src) is None and link.get("src_attr") not in displayed_results(src):
            try:
                src.eval()
            except Exception:
                pass
        try:
            value = float(read_emitted(src, link["src_attr"]))
        except Exception:
            continue
        if math.isfinite(value):
            out.setdefault(tgt.id, {})[key] = (value, str(getattr(src, "title", "") or ""))
    return out


def apply_nodal_signal_inputs(scene, data):
    """Reporte dans `data` (scene serialisee, modifiee en place et rendue) les
    signaux recus par les noeuds nodaux, et les affiche sur ces noeuds."""
    received = nodal_signal_inputs(scene)
    by_id = {getattr(n, "id", None): n for n in getattr(scene, "nodes", []) or []}
    for node in by_id.values():
        for attr, key in dict(getattr(node.__class__, "NODAL_SIGNAL_INPUTS", {}) or {}).items():
            got = received.get(node.id, {}).get(key)
            try:
                node.show_result("sig_" + key, "-" if got is None else "%.6g (de « %s »)" % got)
            except Exception:
                pass
    for d in data.get("nodes", []) or []:
        for key, (value, _src) in received.get(d.get("id"), {}).items():
            d.setdefault("content", {})[key] = repr(value)
    return data


def node_signals(node):
    """{attribut: valeur} selectionnables du modele du noeud (params + resultats)."""
    m = node_model(node)
    return list_model_signals(m) if m is not None else {}


def node_signal_labels(node):
    """{attribut: libellé métier} pour le menu de mapping des signaux."""
    labels = {}
    cls = getattr(node, "__class__", None)
    for key, label, _default in getattr(cls, "FIELDS", []) or []:
        labels[str(key)] = str(label)
    for key, label, _options, _default in getattr(cls, "CHOICES", []) or []:
        labels[str(key)] = str(label)
    for key, label in getattr(cls, "RESULTS", []) or []:
        labels[str(key)] = str(label)
    labels.update(dict(getattr(cls, "SIGNAL_LABELS", {}) or {}))
    labels.update(dict(getattr(node, "SIGNAL_LABELS", {}) or {}))
    labels.update(_own_signal_labels(node))
    for key, label, _default in getattr(cls, "FIELDS", []) or []:
        labels[PREFIXE_CHAMP + str(key)] = "Champ « %s »" % label
    return labels


#: préfixe d'une cible qui est un CHAMP saisi du nœud, et non un attribut de son modèle
PREFIXE_CHAMP = "champ:"
_NOMS_DU_BUS = {"inject_incoming", "_links", "read_emitted", "nodal_signal_inputs"}
_UNITE = r"\((?:[^)]*[\s,;])?(?:°C|K|bar|m?bar|[kM]?Pa|[kM]?W|[kM]?Wh|[kM]?J|kg/s|kg/h|N?m[3³]/[sh]|L/[sh]|m[²³]?|mm|%|s|h|min|-)[^)]*\)"


def lit_les_signaux(node):
    """Le calcul de ce nœud lit-il lui-même le bus (`inject_incoming`, solveur nodal) ?"""
    if getattr(node.__class__, "NODAL_SIGNAL_INPUTS", None) or hasattr(node, "onSignalInputsUpdated"):
        return True
    for cls in node.__class__.__mro__:
        for f in vars(cls).values():
            code = getattr(getattr(f, "fget", None) or f, "__code__", None)
            if code is not None and _NOMS_DU_BUS & set(code.co_names):
                return True
    return False


def champs_recevables(node):
    """{« champ:clé »: valeur} : les champs numériques saisis, que tout nœud peut recevoir
    par signal, même s'il n'a encore jamais été calculé."""
    import re
    if node.__class__.__name__.startswith("CalcNode_Signal") or not hasattr(node, "_params"):
        return {}
    out = {}
    for cle, libelle, defaut in getattr(node.__class__, "FIELDS", []) or []:
        texte = str(node.get_param_text(cle, defaut) or "").strip().replace(",", ".")
        try:
            out[PREFIXE_CHAMP + str(cle)] = float(texte)
        except ValueError:
            if not texte and re.search(_UNITE, str(libelle)):
                out[PREFIXE_CHAMP + str(cle)] = None         # champ facultatif laissé vide
    return out


def received_targets(node):
    """Tout ce que le nœud peut RECEVOIR : consignes de son modèle si son calcul lit le bus,
    puis ses champs saisis."""
    champs = champs_recevables(node)
    consignes = node_signals(node) if lit_les_signaux(node) or not champs else {}
    # un champ déjà proposé comme consigne du modèle ne l'est pas deux fois
    return {**consignes, **{k: v for k, v in champs.items() if k[len(PREFIXE_CHAMP):] not in consignes}}


def valeurs_des_champs(node):
    """{clé de champ: valeur reçue par signal}, sans les valeurs absentes ou non finies."""
    import math
    out = {}
    scene = getattr(node, "scene", None)
    for link in _links(scene) if scene is not None else ():
        cible = str(link.get("tgt_attr"))
        if not cible.startswith(PREFIXE_CHAMP) or _resolve_node_ref(scene, link.get("tgt")) is not node:
            continue
        src = _resolve_node_ref(scene, link.get("src"))
        if src is None or src is node:
            continue
        try:
            v = float(read_emitted(src, link["src_attr"]))
        except (TypeError, ValueError):
            continue                                 # rien d'émis : la valeur saisie reste
        if math.isfinite(v):
            out[cible[len(PREFIXE_CHAMP):]] = v
    return out


def why_no_signal(node):
    """Pourquoi un nœud n'a rien à émettre : son erreur, sinon ce qu'il faut faire."""
    texte = str(getattr(node, "last_error", None) or "").strip()
    if not texte and node.isInvalid():
        texte = str(node.grNode.toolTip() or "").strip()
    return texte or "reliez-le et simulez la scène, puis rouvrez cette fenêtre."


def signal_input_aliases(node):
    """{alias: target | (target, scale)} pour les signaux entrants d'un noeud."""
    aliases = {}
    cls = getattr(node, "__class__", None)
    aliases.update(dict(getattr(cls, "SIGNAL_INPUT_ALIASES", {}) or {}))
    aliases.update(dict(getattr(node, "SIGNAL_INPUT_ALIASES", {}) or {}))
    return aliases


def resolve_signal_target(node, attr, value=None):
    """Résout un alias de signal entrant vers l'attribut backend réellement piloté."""
    target_attr = str(attr)
    target_value = value
    spec = signal_input_aliases(node).get(target_attr)
    if spec is None:
        return target_attr, target_value
    if isinstance(spec, (list, tuple)) and len(spec) >= 2:
        real_attr, scale = spec[0], spec[1]
        if value is not None:
            try:
                target_value = float(value) * float(scale)
            except Exception:
                target_value = value
        return str(real_attr), target_value
    return str(spec), target_value


def inject_incoming(node, model):
    """Injecte, dans `model`, les signaux entrants du noeud (avant son calcul).
    Lit la valeur chez le modele source (deja calcule) et l'ecrit dans le modele cible."""
    scene = getattr(node, "scene", None)
    if scene is None:
        return
    for link in _links(scene):
        tgt_node = _resolve_node_ref(scene, link.get("tgt"))
        if tgt_node is not node:
            continue
        src_node = _resolve_node_ref(scene, link.get("src"))
        if src_node is None:
            continue
        # Rebind in-memory for next passes once resolved from ids.
        link["src"] = src_node
        link["tgt"] = tgt_node
        try:
            value = read_emitted(src_node, link["src_attr"])
            if value is not None:
                target_attr, target_value = resolve_signal_target(node, link["tgt_attr"], value)
                apply_signal(model, target_attr, target_value)
        except Exception:
            pass


def recompute_signal_targets(src_node):
    """Recalcule les nœuds cibles reliés par signal depuis `src_node`.

    Utile pour les nœuds asynchrones (ex. PID temps réel): le graphe de calcul
    standard ne propage pas les sockets signal comme des dépendances d'évaluation.
    """
    scene = getattr(src_node, "scene", None)
    if scene is None:
        return

    seen = set()
    targets = []
    for link in _links(scene):
        link_src = _resolve_node_ref(scene, link.get("src"))
        if link_src is not src_node:
            continue
        tgt = _resolve_node_ref(scene, link.get("tgt"))
        if tgt is None or tgt is src_node:
            continue
        k = id(tgt)
        if k in seen:
            continue
        seen.add(k)
        targets.append(tgt)

    for tgt in targets:
        try:
            if hasattr(tgt, "onSignalInputsUpdated"):
                tgt.onSignalInputsUpdated()
            elif hasattr(tgt, "markDirty"):
                tgt.markDirty()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Horloge de scene (2026-11-16)
# ---------------------------------------------------------------------------
# Un regulateur qui avance le temps (PID adaptatif) PUBLIE l'instant simule ;
# les equipements a dynamique (tuyau avec retard de transport, capteur avec
# constante de temps) le LISENT comme `Timestamp` de leur modele. Sans horloge
# publiee (calcul statique « Simuler »), ils restent en regime permanent :
# c'est le comportement historique, inchange.

def publish_scene_time(scene, t):
    """Publie l'instant simule `t` (s) ; l'horloge ne recule jamais."""
    if scene is None:
        return None
    current = getattr(scene, "_signal_clock_s", None)
    t = float(t)
    if current is None or t >= current:
        scene._signal_clock_s = t
    return scene._signal_clock_s


def scene_time(scene):
    """Instant simule publie sur la scene (s), ou None (regime permanent)."""
    return getattr(scene, "_signal_clock_s", None) if scene is not None else None


def reset_scene_time(scene):
    """Efface l'horloge : la scene revient au regime permanent."""
    if scene is not None and hasattr(scene, "_signal_clock_s"):
        scene._signal_clock_s = None
    if scene is not None and hasattr(scene, "_signal_clock_hold"):
        scene._signal_clock_hold = None


# Convention de tenue de l'horloge (2026-11-26). Le regulateur echantillonne
# publie t puis applique une commande tenue JUSQU'AU pas suivant ('forward',
# defaut historique) ; le rejeu d'une serie chronologique (noeud 980) publie la
# FIN du pas dont la valeur a ete tenue PENDANT l'intervalle ('backward'). Le
# retard de transport en a besoin (ThermodynamicCycles.Signals.dynamics.
# PlugFlowDelay) ; le retard du premier ordre integre deja l'intervalle ecoule.

def set_scene_time_hold(scene, hold):
    """Declare la convention de tenue de l'horloge publiee ('forward'/'backward')."""
    if hold not in ("forward", "backward"):
        raise ValueError("Horloge de scène : tenue %r inconnue (forward ou backward)" % (hold,))
    if scene is not None:
        scene._signal_clock_hold = hold


def scene_time_hold(scene):
    """Convention de tenue de l'horloge publiee ; 'forward' par defaut."""
    return (getattr(scene, "_signal_clock_hold", None) if scene is not None else None) \
        or "forward"


def propagate_from_signal_targets(src_node):
    """Recalcule les cibles de signal de `src_node` PUIS leur aval fluide.

    `recompute_signal_targets` ne recalcule que la cible (la vanne) ; son aval
    (tuyau, capteur) garde l'etat precedent. Un regulateur qui fait avancer le
    temps a besoin que tout l'aval avance avec lui."""
    recompute_signal_targets(src_node)
    scene = getattr(src_node, "scene", None)
    if scene is None:
        return
    for link in _links(scene):
        if _resolve_node_ref(scene, link.get("src")) is not src_node:
            continue
        tgt = _resolve_node_ref(scene, link.get("tgt"))
        if tgt is None or tgt is src_node:
            continue
        try:
            tgt.markDescendantsDirty()
            tgt.evalChildren()
        except Exception:
            pass
