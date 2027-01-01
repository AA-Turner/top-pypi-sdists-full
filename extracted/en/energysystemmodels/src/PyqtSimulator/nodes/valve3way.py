# -*- coding: utf-8 -*-
"""Nœud Vanne 3 voies (Valve3Way) — montage configurable.

Un SEUL nœud couvre les trois montages hydrauliques classiques. Le montage est
un paramètre (liste déroulante) qui RECONSTRUIT la topologie des sockets :

    - « mélange »              : 2 entrées -> 1 sortie (vanne mélangeuse).
        Entrée 1 (face sortie) = branche réseau (débit imposé) ;
        Entrée 2 (perpendiculaire) = branche de mélange (débit recalculé).
    - « injection »            : même topologie 2->1 que le mélange, mais critère
        de dimensionnement propre (branche d'injection) + pompe secondaire.
    - « répartition / décharge » : 1 entrée -> 2 sorties (vanne de répartition).
        Sortie 1 (face entrée) = circuit récepteur ; Sortie 2 = bypass/décharge.

Le montage pilote aussi le critère de bon dimensionnement (autorité de vanne) :
    - répartition/décharge : DP_vanne(voie directe, DPst) = DPls + DPa
    - mélange              : DP_vanne ~= DPlp = DPe
    - injection            : DP_vanne ~= DP_injection
Voir Valve3Way.Object.check_sizing().

Auteur : Zoheir HADID
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_VALVE3WAY
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt
from PyqtSimulator.nodes.signal_bus import inject_incoming

from ThermodynamicCycles.Valve3Way import Valve3Way
from ThermodynamicCycles.Connect import Fluid_connect, detach_port


# Montages proposés dans la liste déroulante (texte exact des options).
MONTAGE_MELANGE = "mélange"
MONTAGE_INJECTION = "injection"
MONTAGE_DECHARGE = "répartition / décharge"
MONTAGE_OPTIONS = [MONTAGE_MELANGE, MONTAGE_INJECTION, MONTAGE_DECHARGE]

# Topologie de sockets + emplacements ("side", y%, dx_px, dy_px) par famille.
#   - mixing   : 2 entrées / 1 sortie
#   - diverting: 1 entrée  / 2 sorties
_TOPO = {
    "mixing": {
        "inputs": [2, 2],
        "outputs": [1],
        "pos_inputs": [("center", 50, -35, 0), ("center", 50, 0, 27)],
        "pos_outputs": [("center", 50, 35, 0)],
        "pos_signal": ("center", 50, 0, 0),
        "mode": "mixing",
    },
    "diverting": {
        "inputs": [2],
        "outputs": [1, 1],
        "pos_inputs": [("center", 50, -35, 0)],
        "pos_outputs": [("center", 50, 35, -12), ("center", 50, 0, 27)],
        "pos_signal": ("center", 50, 0, 0),
        "mode": "diverting",
    },
}


def _montage_to_family(montage):
    """Texte de montage -> famille de topologie ('mixing' | 'diverting')."""
    m = str(montage or MONTAGE_MELANGE).strip().lower()
    if m.startswith("répart") or m.startswith("repart") or "décharge" in m or "decharge" in m or m.startswith("divert"):
        return "diverting"
    return "mixing"  # mélange ET injection partagent la topologie 2->1


def _montage_to_mounting(montage):
    """Texte de montage -> attribut model.mounting ('melange'|'injection'|'decharge')."""
    m = str(montage or MONTAGE_MELANGE).strip().lower()
    if m.startswith("inject"):
        return "injection"
    if _montage_to_family(m) == "diverting":
        return "decharge"
    return "melange"


@register_node(OP_NODE_VALVE3WAY)
class CalcNode_Valve3Way(CalcNode):
    icon = "icons/iso_robinetterie_3voies.svg"
    op_code = OP_NODE_VALVE3WAY
    op_title = "Vanne 3 voies"
    content_label_objname = "calc_node_valve3way"

    # Topologie PAR DÉFAUT (mélange) — sert à la construction initiale et de
    # repli dans getSocketPosition tant que _apply_montage n'a pas fixé les
    # emplacements d'instance.
    SOCKET_POS_INPUTS = _TOPO["mixing"]["pos_inputs"]
    SOCKET_POS_OUTPUTS = _TOPO["mixing"]["pos_outputs"]
    SIGNAL_SOCKET_POS = _TOPO["mixing"]["pos_signal"]
    INPUTS = list(_TOPO["mixing"]["inputs"])
    OUTPUTS = list(_TOPO["mixing"]["outputs"])
    HEIGHT = 420
    FIELDS = [
        # OUVERTURE (%) = commande UNIQUE de la vanne (actionneur pur). Manuelle par
        # défaut ; un régulateur EXTERNE (PID) peut la piloter via un signal entrant.
        # 100 % = voie directe grande ouverte, voie perpendiculaire fermée.
        ("opening", "Ouverture (%)", 100.0),
        # NB: le Kvs N'EST PAS saisi ici — il est déduit du DN (choix ci-dessous).
        ("rangeability", "Rangeability R (equal-percentage)", 50.0),
        ("fmax", "Débit max (kg/s)", 10.0),
        ("fmin", "Débit min (kg/s)", 0.1),
        ("dpvar", "ΔP branche variable (bar)", 0.0),
        ("flowdes", "Débit design autorité (kg/s, 0=Fmax)", 0.0),
    ]
    # Signal entrant (PID) -> commande d'ouverture du modèle (alpha, ratio 0-1).
    # L'ouverture UI (%) se grise automatiquement quand un signal pilote `alpha`.
    FIELD_SIGNAL_ATTR = {
        "opening": "alpha",
    }
    CHOICES = [
        ("montage", "Montage", MONTAGE_OPTIONS, MONTAGE_MELANGE),
        ("vc", "Caractéristique vanne (loi exacte)",
         ["linear", "equal_percentage", "parabolic", "quick_opening"], "linear"),
        ("curve", "Courbe fabricant (table interp.)",
         ["— (loi exacte)", "equal_percentage_50", "equal_percentage_25",
          "equal_percentage_100", "lineaire", "quick_opening", "parabolique"],
         "— (loi exacte)"),
        # Le DN DEDUIT le Kvs de la voie directe (l'utilisateur ne saisit pas de Kv).
        ("dn", "DN (déduit le Kvs)",
         ["DN08", "DN10", "DN15", "DN20", "DN25", "DN32", "DN40", "DN50",
          "DN65", "DN80", "DN100", "DN125", "DN150"], "DN25"),
    ]
    RESULTS = [
        ("opening", "Ouverture (%)"),
        ("alpha", "Ratio α effectif (-)"),
        ("kvseff", "Kvs voie directe eff. (m3/h)"),
        ("dp", "Perte de charge vanne max (Pa)"),
        ("authority", "Autorité a (-)"),
        # Kvs visant l'autorité cible (ASHRAE HVAC S&E 2024, ch. 46, éq. 1 p. 46.10)
        ("kvsreco", "Kvs recommandé (m3/h)"),
        ("sizing", "Dimensionnement"),
        ("out2", "Débit sortie 2 / décharge (kg/s)"),
        # gain local du procédé vu par un régulateur (mélange seulement)
        ("gain", "Gain dT/dα (K par % d'ouverture)"),
    ]

    def imposed_pressure_bar(self):
        """Pression (bar) que la vanne impose à SON amont (propagation aval->amont).

        Composition le long du réseau : = pression imposée EN AVAL
        (`downstream_imposed_pressure_bar`, ex. nœud Sortie) AUGMENTÉE de la perte de
        charge de la VOIE DIRECTE de la vanne (dp_in1_bar), déjà calculée par le
        modèle au débit courant. Ainsi la Source amont, en lisant
        `downstream_imposed_pressure_bar()`, récupère P_source = P_sortie + ΔP_vanne.
        Renvoie None si aucune pression n'est imposée en aval (pas de propagation).
        LECTURE SEULE (aucun calcul thermo ici : on lit la ΔP déjà résolue)."""
        down = self.downstream_imposed_pressure_bar()
        if down is None:
            return None
        dp = getattr(self._model, "dp_in1_bar", 0.0) or 0.0
        return float(down) + float(dp)

    def initSettings(self):
        super().initSettings()
        # Emplacements de sockets par INSTANCE (None => repli sur les attributs de
        # classe = topologie mélange). Fixés par _apply_montage.
        self._pos_inputs = None
        self._pos_outputs = None
        self._pos_signal = None
        # Famille de topologie actuellement construite (évite les rebuilds inutiles).
        self._applied_family = "mixing"
        self._model = Valve3Way.Object(mode="mixing")

    # ------------------------------------------------------------------
    # Positions de socket par instance (le montage peut différer d'un nœud à
    # l'autre ; on ne peut pas s'appuyer sur les seuls attributs de classe).
    # ------------------------------------------------------------------
    def getSocketPosition(self, index, position, num_out_of=1):
        cls = self.__class__
        saved = (cls.SOCKET_POS_INPUTS, cls.SOCKET_POS_OUTPUTS, cls.SIGNAL_SOCKET_POS)
        try:
            if self._pos_inputs is not None:
                cls.SOCKET_POS_INPUTS = self._pos_inputs
            if self._pos_outputs is not None:
                cls.SOCKET_POS_OUTPUTS = self._pos_outputs
            if self._pos_signal is not None:
                cls.SIGNAL_SOCKET_POS = self._pos_signal
            return super().getSocketPosition(index, position, num_out_of)
        finally:
            cls.SOCKET_POS_INPUTS, cls.SOCKET_POS_OUTPUTS, cls.SIGNAL_SOCKET_POS = saved

    # ------------------------------------------------------------------
    # Reconstruction de la topologie de sockets selon le montage.
    # ------------------------------------------------------------------
    def _apply_montage(self, force=False):
        montage = self.choice("montage", MONTAGE_MELANGE)
        family = _montage_to_family(montage)
        topo = _TOPO[family]

        # Mémoriser les emplacements d'instance (utilisés par getSocketPosition).
        self._pos_inputs = topo["pos_inputs"]
        self._pos_outputs = topo["pos_outputs"]
        self._pos_signal = topo["pos_signal"]

        # Aligner le mode du modèle + le montage (critère d'autorité).
        if not isinstance(self._model, Valve3Way.Object) or self._model.mode != topo["mode"]:
            self._model = Valve3Way.Object(mode=topo["mode"])
        self._model.mounting = _montage_to_mounting(montage)

        if family == self._applied_family and not force:
            self._apply_socket_tooltips(family)
            return  # topologie déjà en place : rien à reconstruire

        # --- Reconstruction effective des sockets ---
        try:
            # 1) Détacher les arêtes des sockets qui vont disparaître.
            for s in list(self.inputs) + list(self.outputs):
                try:
                    s.removeAllEdges(silent=True)
                except TypeError:
                    s.removeAllEdges()

            # 2) Recréer les sockets (les positions d'instance sont déjà fixées,
            #    donc les nouveaux grSockets se placent correctement à leur init).
            has_signal = bool(getattr(self.__class__, "HAS_SIGNAL_SOCKET", True))
            outputs = list(topo["outputs"]) + ([5] if has_signal else [])
            self.initSockets(list(topo["inputs"]), outputs, reset=True)
            self.SIGNAL_SOCKET_INDEX = (len(outputs) - 1) if has_signal else None

            # 3) Rafraîchir positions/arêtes.
            for s in list(self.inputs) + list(self.outputs):
                try:
                    s.setSocketPosition()
                except Exception:
                    pass
            try:
                self.updateConnectedEdges()
            except Exception:
                pass
            if getattr(self, "grNode", None) is not None:
                self.grNode.update()

            self._applied_family = family
        except Exception:
            # En cas d'échec de reconstruction, on ne casse pas le nœud.
            pass

        self._apply_socket_tooltips(family)

    def _apply_socket_tooltips(self, family=None):
        """Infobulles explicites selon la topologie courante."""
        if family is None:
            family = self._applied_family
        try:
            if family == "diverting":
                if len(self.inputs) >= 1 and getattr(self.inputs[0], "grSocket", None):
                    self.inputs[0].grSocket.setToolTip(
                        "Entrée : débit primaire (constant en montage décharge)."
                    )
                if len(self.outputs) >= 1 and getattr(self.outputs[0], "grSocket", None):
                    self.outputs[0].grSocket.setToolTip(
                        "Sortie 1 (face entrée) : circuit récepteur (débit variable)."
                    )
                if len(self.outputs) >= 2 and getattr(self.outputs[1], "grSocket", None):
                    self.outputs[1].grSocket.setToolTip(
                        "Sortie 2 (perpendiculaire) : bypass / décharge."
                    )
            else:
                if len(self.inputs) >= 1 and getattr(self.inputs[0], "grSocket", None):
                    self.inputs[0].grSocket.setToolTip(
                        "Entrée 1 (face sortie) : branche réseau, débit imposé."
                    )
                if len(self.inputs) >= 2 and getattr(self.inputs[1], "grSocket", None):
                    self.inputs[1].grSocket.setToolTip(
                        "Entrée 2 (perpendiculaire) : branche de mélange, débit recalculé."
                    )
                if len(self.outputs) >= 1 and getattr(self.outputs[0], "grSocket", None):
                    self.outputs[0].grSocket.setToolTip(
                        "Sortie : départ mélangé/injecté régulé."
                    )
        except Exception:
            pass

    # ------------------------------------------------------------------
    # (Dé)sérialisation : rebâtir la topologie sauvegardée AVANT que la lib ne
    # tente de faire correspondre les sockets par index (sinon types/comptes
    # incohérents).
    # ------------------------------------------------------------------
    def deserialize(self, data, hashmap={}, restore_id=True, *args, **kwargs):
        try:
            content = data.get("content", {}) if isinstance(data, dict) else {}
            montage = content.get("choice_montage")
            if montage:
                self.set_choice_text("montage", montage)
                self._apply_montage(force=True)
        except Exception:
            pass
        return super().deserialize(data, hashmap, restore_id, *args, **kwargs)

    # ------------------------------------------------------------------
    # Application des paramètres communs au modèle.
    # ------------------------------------------------------------------
    def _push_params(self, M):
        M.mounting = _montage_to_mounting(self.choice("montage", MONTAGE_MELANGE))
        # Commande d'ouverture MANUELLE (%) -> alpha (ratio 0-1). Un signal PID
        # entrant (inject_incoming) écrasera ensuite M.alpha si présent.
        opening_pct = self.num("opening", 100.0)
        M.alpha = max(0.0, min(1.0, opening_pct / 100.0))
        M.rangeability = self.num("rangeability")
        M.F_max = self.num("fmax")
        M.F_min = self.num("fmin")

        # DIMENSIONNEMENT : le Kvs n'est PAS saisi -> DEDUIT du DN (resolve_kvs).
        # (Plus tard : DN + type/produit via base de donnees -> M.valve_type.)
        M.DN = self.choice("dn", "DN25")
        M.valve_type = None
        M.Kvs_bypass = None          # bypass derive (ratio * Kvs voie directe)
        M.resolve_kvs()              # Kvs voie directe deduit du DN

        # Caractéristique :
        #  - « Courbe fabricant » choisie -> table interpolée de la bibliothèque
        #    (equipourcentage en interp. LOG) ;
        #  - sinon les 4 formes standard sont calculées par LOI ANALYTIQUE EXACTE
        #    (linear x, equal_percentage/log R^(x-1), parabolic x^2, quick sqrt(x)).
        vc = self.choice("vc", "linear")
        curve = self.choice("curve", "— (loi exacte)")
        if curve and not curve.startswith("—") and curve != "-":
            if M.load_characteristic_preset(curve) is None:
                M.valve_characteristic = vc
                M.set_characteristic_table(None)
        else:
            M.valve_characteristic = vc
            M.set_characteristic_table(None)

        dpvar = self.num("dpvar", 0.0)
        M.dp_control_branch_bar = dpvar if dpvar and dpvar > 0 else None
        flowdes = self.num("flowdes", 0.0)
        M.design_flow_kg_s = flowdes if flowdes and flowdes > 0 else None

    def _show_common_results(self, M):
        self.show_result("opening", fmt(M.opening, "%.1f"))
        self.show_result("alpha", fmt(M.alpha, "%.3f"))
        self.show_result("kvseff", fmt(M.Kvs, "%.2f"))
        self.show_result("dp", fmt(M.delta_P, "%.2f"))
        g = getattr(M, "gain_T_per_opening", None)
        self.show_result("gain", fmt(g / 100.0, "%.4g") if g is not None else "-")
        try:
            sizing = M.check_sizing()
            a = sizing.get("authority")
            self.show_result("authority", fmt(a, "%.2f") if a is not None else "n/d")
            self.show_result("sizing", str(sizing.get("verdict") or "n/d"))
            reco = sizing.get("recommended_Kvs")
            self.show_result("kvsreco", fmt(reco, "%.3f") if reco is not None else "n/d")
        except Exception:
            self.show_result("authority", "n/d")
            self.show_result("sizing", "n/d")
            self.show_result("kvsreco", "n/d")

    def evalOperation(self, input1, input2):
        # S'assurer que la topologie correspond au montage courant.
        self._apply_montage()
        family = self._applied_family
        M = self._model if isinstance(self._model, Valve3Way.Object) else Valve3Way.Object(
            mode=_TOPO[family]["mode"])

        if family == "diverting":
            # 1 entrée -> 2 sorties (répartition / décharge).
            inlet = make_fluid_port(input1)
            # Détacher l'entrée du réseau de la passe précédente AVANT de reconnecter
            # (modèle persistant ré-évalué) : évite l'accumulation Kirchhoff (débit
            # qui explose) et l'imbrication des callbacks. Cf. Connect.detach_port.
            detach_port(M.Inlet)
            Fluid_connect(M.Inlet, inlet)
            self._push_params(M)
            inject_incoming(self, M)
            M.calculate()
            self._model = M
            self._show_common_results(M)
            self.show_result("out2", fmt(M.Outlet2.F, "%.4f"))
            self.value = [fluid_out(M.Outlet1), fluid_out(M.Outlet2)]
            return self.value

        # mélange / injection : 2 entrées -> 1 sortie.
        a = make_fluid_port(input1)
        b = make_fluid_port(input2)
        # Détacher les entrées du réseau de la passe précédente AVANT de reconnecter
        # (modèle persistant ré-évalué) : évite l'accumulation Kirchhoff (débit qui
        # explose) et l'imbrication des callbacks. Cf. Connect.detach_port.
        detach_port(M.Inlet1)
        detach_port(M.Inlet2)
        Fluid_connect(M.Inlet1, a)
        Fluid_connect(M.Inlet2, b)
        self._push_params(M)
        inject_incoming(self, M)
        M.calculate()
        self._model = M
        self._show_common_results(M)
        self.show_result("out2", "-")
        # La vanne DÉTERMINE le débit de la voie PERPENDICULAIRE (Inlet2) — le débit
        # imposé côté source n'a pas de sens sur cette branche. On le renvoie au nœud
        # amont perpendiculaire pour que ses capteurs affichent le vrai débit traversé.
        self._push_branch_flow(1, M.Inlet2.F)
        self.value = fluid_out(M.Outlet)
        return self.value

    def _push_branch_flow(self, socket_index, flow_kgs):
        """Propage vers l'amont (nœud sur l'entrée `socket_index`) un débit RECALCULÉ
        par la vanne (kg/s), pour que la branche l'affiche. Met à jour la valeur
        publiée du nœud amont (F) et ré-évalue ses AUTRES enfants (capteurs). Pur
        câblage d'affichage : aucun calcul thermo ici. Garde anti-boucle."""
        if flow_kgs is None or getattr(self, "_pushing_flow", False):
            return
        try:
            up, _ = self.getInputWithSocketIndex(socket_index)
        except Exception:
            up = None
        if up is None:
            return
        v = getattr(up, "value", None)
        if not isinstance(v, (list, tuple)) or len(v) < 4:
            return
        self._pushing_flow = True
        try:
            up.value = [v[0], flow_kgs, v[2], v[3]]     # F en kg/s (format interne)
            for child in up.getChildrenNodes():
                if child is self:
                    continue
                try:
                    child.markDirty(True)
                    child.eval()
                except Exception:
                    pass
        finally:
            self._pushing_flow = False

    def onInputChanged(self, socket=None):
        # Un changement de la liste « Montage » peut reconstruire les sockets.
        try:
            self._apply_montage()
        except Exception:
            pass
        super().onInputChanged(socket)

    def onSignalInputsUpdated(self):
        """Recalcule localement la vanne après mise à jour d'un signal entrant
        (évite un eval() complet du graphe, robuste aux boucles fluides)."""
        M = self._model if isinstance(self._model, Valve3Way.Object) else None
        if M is None:
            return
        try:
            self._push_params(M)
            inject_incoming(self, M)
            M.calculate()
            self._show_common_results(M)
            if self._applied_family == "diverting":
                self.show_result("out2", fmt(M.Outlet2.F, "%.4f"))
                self.value = [fluid_out(M.Outlet1), fluid_out(M.Outlet2)]
            else:
                self.show_result("out2", "-")
                self._push_branch_flow(1, M.Inlet2.F)
                self.value = fluid_out(M.Outlet)
            self.markDirty(False)
            self.markInvalid(False)
        except Exception:
            pass
