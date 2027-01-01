# -*- coding: utf-8 -*-
"""Simulation temporelle d'une scène quelconque, pas à pas.

`HydraulicNetwork.simulate` ne connaît que les réseaux hydrauliques (bâches, PID).
Ici, à chaque pas : les nœuds « Séries chronologiques » prennent la valeur de
l'instant, les équipements à mémoire (ballon, batterie, sonde, tuyau à retard)
avancent du pas, puis la scène est recalculée et ses résultats sont relevés.

Même calcul que « Simuler la scène sur toute la série » du nœud 980, avec la durée
et le pas choisis. Pas plus petit que celui du fichier : la valeur est tenue. Pas
plus grand : le fichier est agrégé avec les méthodes choisies dans le nœud.
"""
import re
from collections import Counter

from PyqtSimulator.nodes.signal_bus import (
    _links, _resolve_node_ref, propagate_from_signal_targets, publish_scene_time,
    reset_scene_time, set_scene_time_hold)
from PyqtSimulator.nodes.time_series import _first_number

OP_PID, OP_SERIE = 910, 980
#: nœuds qui lisent l'horloge de la scène (générateurs, PID, tout-ou-rien, prix spot)
MODULES_HORLOGE = ("signal_generators", "signal_adaptive_pid", "signal_onoff", "spot_price_fr")

RIEN_NE_VARIE = (
    "rien ne varie dans le temps dans cette scène. Ajouter un nœud « Séries chronologiques » "
    "relié par un signal à un équipement, ou un équipement à mémoire (ballon, bâche, batterie).")
SERIE_NON_RELIEE = (
    "le nœud « Séries chronologiques » n'est relié à aucun équipement. Tirer une liaison depuis "
    "son raccord de signal, puis choisir la colonne à transmettre.")


class ResultatPasAPas:
    """Résultat : `frame` (une ligne par pas), `times` (s, début de pas), messages."""

    def __init__(self, frame, times, steps, completed, events):
        self.frame, self.times, self.steps = frame, times, steps
        self.completed, self.events = completed, events
        #: nombre de pas demandés, premier pas calculé, et reprise possible à un pas donné
        self.n_steps, self.first_step, self.resumable = steps, 0, False
        self.component_history, self.pid_loops, self.levels = {}, (), {}


def series_reliees(scene):
    """Nœuds « Séries chronologiques » qui émettent vers au moins un nœud."""
    sources = [_resolve_node_ref(scene, l.get("src")) for l in _links(scene)
               if _resolve_node_ref(scene, l.get("tgt")) is not None]
    return [n for n in scene.nodes if getattr(n, "op_code", None) == OP_SERIE
            and any(s is n for s in sources)]


def _a_horloge(n):
    if type(n).__module__.rsplit(".", 1)[-1] in MODULES_HORLOGE:
        return True
    # nœud qui ne suit l'horloge que dans certains modes (bâtiment 995 en calcul annuel)
    suit = getattr(n, "suit_l_horloge", None)
    try:
        return bool(suit()) if callable(suit) else False
    except Exception:
        return False


def refus(scene):
    """Raison pour laquelle rien n'évoluerait dans cette scène, sinon None."""
    if series_reliees(scene):
        return None
    codes = [getattr(n, "op_code", None) for n in scene.nodes]
    if OP_SERIE in codes:
        return SERIE_NON_RELIEE
    if any(hasattr(n, "arm_time_step") or _a_horloge(n) for n in scene.nodes):
        return None
    return RIEN_NE_VARIE


def _colonnes(scene):
    """[(nœud, clé, nom de colonne)] de tous les résultats affichés."""
    noms = Counter(n.get_display_name_text() for n in scene.nodes
                   if hasattr(n, "get_display_name_text"))
    out = []
    for n in scene.nodes:
        if getattr(n, "op_code", None) == OP_SERIE or not hasattr(n, "get_result_text"):
            continue
        nom = n.get_display_name_text()
        if noms[nom] > 1:
            nom = "%s #%s" % (nom, n.id)
        for cle, libelle in getattr(type(n), "RESULTS", []) or []:
            out.append((n, cle, "%s — %s" % (nom, libelle)))
    return out


def _indice(p, t):
    """Pas du fichier qui contient l'instant `t` ; None après la fin."""
    import numpy as np
    if not len(p) or t >= float(p.time_s[-1]) + float(p.dt_s[-1]) - 1e-6:
        return None
    return max(0, int(np.searchsorted(np.asarray(p.time_s, float), t + 1e-6, side="right")) - 1)


def reprenable(scene):
    """Vrai si la simulation peut repartir d'un pas quelconque : aucun équipement à mémoire
    (ballon, bâche…) ni régulateur, donc chaque pas ne dépend que de son instant."""
    return not any(_memoire_active(n) or getattr(n, "op_code", None) == OP_PID for n in scene.nodes)


def _memoire_active(n):
    """Équipement à mémoire dont la mémoire sert vraiment : un tuyau sans retard de transport ou une
    sonde sans constante de temps portent le protocole sans rien retenir d'un pas au suivant."""
    return hasattr(n, "arm_time_step") and bool(getattr(n, "time_memory_active", lambda: True)())


def raison_grisee(scene):
    """Raison de griser « Simulation temporelle » pour une scène non hydraulique, sinon None.
    Plus stricte que `refus` : un capteur sans constante de temps ne fait rien évoluer."""
    raison = refus(scene)
    if raison is None and not series_reliees(scene) and not any(
            _memoire_active(n) or _a_horloge(n) for n in scene.nodes):
        raison = RIEN_NE_VARIE
    return raison


def _bouclee(scene):
    return any(type(n).__module__.rsplit(".", 1)[-1] == "recycle_tear" for n in scene.nodes)


def simuler(widget, duree_s, pas_s, progress=None, premier_pas=0):
    """Simule la scène de `widget` ; `progress(i, n)` rend False pour arrêter.

    `premier_pas` > 0 reprend un calcul long à ce pas (calcul par tranches) : permis seulement
    si `reprenable(scene)`, sinon ValueError. Le résultat ne contient alors que les pas calculés ;
    `n_steps` donne le nombre de pas de la durée entière."""
    import numpy as np
    import pandas as pd
    scene = widget.scene
    raison = refus(scene)
    if raison:
        raise ValueError(raison)
    series = series_reliees(scene)
    memoire = [n for n in scene.nodes if hasattr(n, "arm_time_step")]
    horloge = [n for n in scene.nodes if _a_horloge(n)]
    # Une scène à mémoire avance par propagation (un seul pas par équipement) ; sinon
    # elle est recalculée en entier, boucles fermées et réseaux maillés compris.
    en_aval = {id(n) for s in series for n in s._downstream()}
    autonomes = [n for n in horloge if id(n) not in en_aval]
    par_propagation = bool(memoire) or any(
        getattr(n, "op_code", None) == OP_PID for n in scene.nodes)
    evenements, remplaces = [], []
    for s in series:
        p = s.player()
        pas_fichier = float(np.median(p.dt_s)) if len(p) else pas_s
        if pas_s > pas_fichier * (1 + 1e-6):
            r = s.rules()
            remplaces.append((s, p))
            s._player = s.table().player("%g s" % pas_s, r["methods"], list(p.columns),
                                         s.choice("fill", "none"), s.choice("origin", "start"))
            evenements.append((0.0, "%s : fichier au pas de %g s, agrégé au pas de %g s"
                               % (s.get_display_name_text(), pas_fichier, pas_s)))
    n_pas = max(1, int(np.ceil(duree_s / pas_s - 1e-9)))
    # Scène bouclée (nœud Bouclage) sans mémoire active : la propagation d'un seul passage laisserait
    # les boucles ouvertes (le bouclage garderait son estimation) ; chaque pas est recalculé en entier.
    if par_propagation and _bouclee(scene) and reprenable(scene):
        par_propagation = False
    premier_pas = int(premier_pas)
    if premier_pas and not reprenable(scene):
        raise ValueError("reprise impossible : la scène contient un équipement à mémoire ou un régulateur, "
                         "elle se calcule d'un seul tenant")
    if series:
        fin = max(float(s.player().time_s[-1]) + float(s.player().dt_s[-1]) for s in series)
        possible = max(1, int(np.ceil(fin / pas_s - 1e-9)))
        if possible < n_pas:
            evenements.append((fin, "fin du fichier de mesures : simulation arrêtée"))
            n_pas = possible
    colonnes, lignes, temps, invalides = _colonnes(scene), [], [], set()
    collecte, bloque = getattr(widget, "_collect", None), widget.blockSignals(True)
    widget._collect = []
    termine = True
    try:
        for s in series:
            s._index = 0
        reset_scene_time(scene)
        widget.simulate()
        for n in memoire:
            n.reset_time_state()
        if not 0 <= premier_pas < n_pas:
            raise ValueError("reprise au pas %d hors de la simulation (%d pas)" % (premier_pas, n_pas))
        for i in range(premier_pas, n_pas):
            if progress is not None and progress(i, n_pas) is False:
                termine = False
                evenements.append((i * pas_s, "simulation interrompue"))
                break
            t, dt = i * pas_s, min(pas_s, duree_s - i * pas_s)
            for s in series:
                k = _indice(s.player(), t)
                if k is not None:
                    s.set_index(k)
            for n in memoire:
                n.arm_time_step(dt)
            publish_scene_time(scene, t + dt)
            set_scene_time_hold(scene, "backward")
            if par_propagation:
                for n in series:
                    propagate_from_signal_targets(n)
                for n in autonomes:
                    n.markDirty()
                    n.eval()
                    propagate_from_signal_targets(n)
                for n in memoire:               # équipement non atteint par un signal
                    if n.time_step_pending():
                        n.markDirty()
                        n.eval()
                        n.markDescendantsDirty()
                        n.evalChildren()
                if series:
                    series[0]._refresh_displays()
            else:
                widget._collect = []
                widget.simulate()
            ligne = {"t_s": t, "dt_s": dt}
            for s in series:
                p = s.player()
                ligne.update({str(c): float(v) for c, v in zip(p.columns, p._values[s._index])})
            for n, cle, nom in colonnes:
                v = _first_number(n.get_result_text(cle, ""))
                if v is not None:
                    ligne[nom] = v
            for n in scene.nodes:
                if n.isInvalid() and n not in invalides:
                    invalides.add(n)
                    evenements.append((t, "« %s » n'est pas calculé : %s" % (
                        n.title, (n.grNode.toolTip() or "raison non donnée").split("\n")[0])))
            lignes.append(ligne)
            temps.append(t)
    finally:
        reset_scene_time(scene)
        for s, p in remplaces:
            s._player, s._index = p, 0
        widget._collect = collecte
        widget.blockSignals(bloque)
    frame = pd.DataFrame(lignes)
    if series and series[0] not in [s for s, _ in remplaces] and len(frame):
        frame.index = [str(series[0].player().frame.index[0]
                           + pd.Timedelta(seconds=t)) if hasattr(
                               series[0].player().frame.index[0], "year") else t for t in temps]
    resultat = ResultatPasAPas(frame, temps, len(lignes), termine and not invalides, evenements)
    resultat.n_steps, resultat.first_step = n_pas, premier_pas
    resultat.resumable = reprenable(scene)
    return resultat


# --- fenêtre de résultats ------------------------------------------------------
def groupes(frame, par_graphique=8):
    """[(unité, [colonnes])] des colonnes numériques qui varient, par unité."""
    out = {}
    for c in frame.columns:
        if c in ("t_s", "dt_s"):
            continue
        v = frame[c].dropna()
        if len(v) < 2 or float(v.max()) - float(v.min()) <= 1e-9 * max(1.0, abs(float(v.max()))):
            continue
        m = re.search(r"[(\[]([^()\[\]]*)[)\]]\s*$", str(c))
        out.setdefault(m.group(1).split(",")[-1].strip() if m else "", []).append(c)
    return [(u, cs[i:i + par_graphique]) for u, cs in out.items()
            for i in range(0, len(cs), par_graphique)]


def echelle(duree_s):
    """(diviseur, unité) lisible pour l'axe du temps."""
    for limite, d, u in ((600, 1.0, "s"), (7200, 60.0, "min"), (4 * 86400, 3600.0, "h")):
        if duree_s <= limite:
            return d, u
    return 86400.0, "jours"
